"""Pipeline orchestration service - coordinates multi-agent IVR generation."""

import asyncio
import logging
import traceback
from typing import Optional, Dict, Any, List
from datetime import datetime

from schemas.ivr import (
    PipelineState, AgentStep, RequirementAnalysis, IVRFlow,
    ValidationResult, OptimizationResult, IVRConfig
)
from agents.requirement_analyzer import RequirementAnalyzerAgent
from agents.flow_designer import FlowDesignerAgent
from agents.validator import ValidationAgent
from agents.optimizer import OptimizationAgent
from agents.exporter import ExporterAgent
from utils.helpers import generate_session_id, get_timestamp

logger = logging.getLogger(__name__)


class IVRPipeline:
    """
    Multi-agent pipeline for IVR generation.
    Coordinates 5 agents in sequence with state management.
    """
    
    def __init__(self):
        self.agents = {
            "requirement_analyzer": RequirementAnalyzerAgent(),
            "flow_designer": FlowDesignerAgent(),
            "validator": ValidationAgent(),
            "optimizer": OptimizationAgent(),
            "exporter": ExporterAgent()
        }
        self.active_sessions: Dict[str, PipelineState] = {}
    
    async def run_pipeline(
        self, 
        input_text: str, 
        filename: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> PipelineState:
        """
        Run the complete multi-agent pipeline.
        
        Args:
            input_text: Raw text or parsed document content
            filename: Optional filename if from upload
            session_id: Optional existing session ID
            
        Returns:
            Complete pipeline state with all steps
        """
        logger.info(f"Starting pipeline - input length: {len(input_text)}, filename: {filename}")
        
        # Create or retrieve session
        if session_id and session_id in self.active_sessions:
            state = self.active_sessions[session_id]
            logger.info(f"Resuming existing session: {session_id}")
        else:
            session_id = session_id or generate_session_id()
            state = PipelineState(
                session_id=session_id,
                input_text=input_text[:500] + "..." if len(input_text) > 500 else input_text,
                status="running",
                steps=[]
            )
            self.active_sessions[session_id] = state
            logger.info(f"Created new session: {session_id}")
        
        try:
            logger.info(f"[{session_id}] Step 1/5: Requirement Analysis")
            # Step 1: Requirement Analysis
            await self._run_agent_step(
                state, "requirement_analyzer",
                self.agents["requirement_analyzer"].analyze,
                input_text, filename
            )
            logger.info(f"[{session_id}] Requirement Analysis completed")
            
            # Get requirements for next step
            requirements_data = state.steps[-1].output
            requirements = RequirementAnalysis(**requirements_data)
            logger.info(f"[{session_id}] Extracted requirements: business_type={requirements.business_type}, intents={requirements.intents}")

            # Check if input is valid business/IVR-related content
            if not requirements.is_valid_input:
                logger.warning(f"[{session_id}] Input validation failed: {requirements.validation_message}")
                state.status = "validation_failed"
                # Mark the requirement_analyzer step as error
                if state.steps:
                    state.steps[-1].status = "error"
                    state.steps[-1].output = {
                        **state.steps[-1].output,
                        "error": requirements.validation_message or "Input is not business/IVR-related",
                        "is_valid_input": False
                    }
                    state.steps[-1].logs.append(
                        f"[{get_timestamp()}] [RequirementAnalyzer] Validation failed: {requirements.validation_message}"
                    )
                return state

            logger.info(f"[{session_id}] Step 2/5: Flow Design")
            # Step 2: Flow Design
            await self._run_agent_step(
                state, "flow_designer",
                self.agents["flow_designer"].design,
                requirements
            )
            logger.info(f"[{session_id}] Flow Design completed")
            
            # Get flow for next step
            flow_data = state.steps[-1].output
            flow = IVRFlow(**flow_data)
            logger.info(f"[{session_id}] Designed flow: {len(flow.nodes)} nodes")
            
            logger.info(f"[{session_id}] Step 3/5: Validation")
            logger.info(f"[{session_id}] Validating flow with {len(flow.nodes)} nodes, start_node: {flow.start_node}")
            # Step 3: Validation
            await self._run_agent_step(
                state, "validator",
                self.agents["validator"].validate,
                flow
            )
            logger.info(f"[{session_id}] Validation completed")
            
            # Get validation result
            validation_data = state.steps[-1].output
            validation = ValidationResult(**validation_data)
            logger.info(f"[{session_id}] Validation result: status={validation.validation_status}, issues={len(validation.issues_found)}")
            
            # Use corrected flow if available
            if validation.corrected_flow:
                original_node_count = len(flow.nodes)
                flow = validation.corrected_flow
                state.steps[-1].logs.append(
                    f"[{get_timestamp()}] [Pipeline] Using corrected flow from validator"
                )
                logger.info(f"[{session_id}] Using corrected flow from validator: {original_node_count} -> {len(flow.nodes)} nodes")
                logger.info(f"[{session_id}] Corrected flow start_node: {flow.start_node}")
            else:
                logger.info(f"[{session_id}] No corrected flow available, using original flow")
            
            logger.info(f"[{session_id}] Step 4/5: Optimization")
            # Step 4: Optimization
            optimization_success = await self._run_agent_step_with_recovery(
                state, "optimizer",
                self.agents["optimizer"].optimize,
                flow
            )

            if not optimization_success:
                # Optimization failed - store error state for retry
                logger.error(f"[{session_id}] Optimization failed - waiting for user retry")
                state.status = "optimization_failed"
                state.retry_available = True
                state.retry_step = "optimizer"
                state.retry_input = flow.model_dump()
                return state

            logger.info(f"[{session_id}] Optimization completed")

            # Get optimized flow
            optimization_data = state.steps[-1].output
            optimization = OptimizationResult(**optimization_data)
            flow = optimization.optimized_flow
            logger.info(f"[{session_id}] Optimization applied: {len(optimization.changes_made)} changes")
            logger.info(f"[{session_id}] Optimized flow: {len(flow.nodes)} nodes, start_node: {flow.start_node}")
            
            logger.info(f"[{session_id}] Step 5/5: Export")
            # Step 5: Export
            await self._run_agent_step(
                state, "exporter",
                self.agents["exporter"].export,
                flow,
                requirements.business_type,
                requirements.language
            )
            logger.info(f"[{session_id}] Export completed")
            
            # Get final config
            config_data = state.steps[-1].output
            final_config = IVRConfig(**config_data)
            
            logger.info(f"[{session_id}] Final config generated: {len(final_config.flow.nodes)} nodes, version={final_config.version}")
            
            # Complete pipeline
            state.final_output = final_config
            state.status = "completed"
            state.current_step = len(state.steps)
            logger.info(f"[{session_id}] Pipeline completed successfully!")

        except Exception as e:
            logger.error(f"[{session_id}] Pipeline error: {str(e)}")
            logger.error(f"[{session_id}] Traceback: {traceback.format_exc()}")
            state.status = "error"
            # Add error step
            error_step = AgentStep(
                agent_name="Pipeline",
                status="error",
                output={"error": str(e), "traceback": traceback.format_exc()},
                logs=[f"[{get_timestamp()}] [Pipeline] Error: {str(e)}"],
                timestamp=get_timestamp()
            )
            state.steps.append(error_step)

        return state

    async def retry_step(self, session_id: str, step_name: str) -> Optional[PipelineState]:
        """
        Retry a failed step in the pipeline.

        Args:
            session_id: Session ID to retry
            step_name: Name of the step to retry (e.g., 'optimizer')

        Returns:
            Updated PipelineState or None if session not found
        """
        state = self.active_sessions.get(session_id)
        if not state:
            logger.error(f"[{session_id}] Session not found for retry")
            return None

        if step_name == "optimizer":
            return await self._retry_optimizer(state)

        logger.error(f"[{session_id}] Unknown retry step: {step_name}")
        return None

    async def _retry_optimizer(self, state: PipelineState) -> PipelineState:
        """Retry the optimization step."""
        session_id = state.session_id
        logger.info(f"[{session_id}] Retrying optimization step")

        # Find the last flow before optimization failed
        flow = None
        for step in reversed(state.steps):
            if step.agent_name == "validator" and step.status == "completed":
                validation_data = step.output
                if validation_data and "corrected_flow" in validation_data:
                    from schemas.ivr import IVRFlow
                    flow = IVRFlow(**validation_data["corrected_flow"])
                    break
                elif validation_data and "flow" in validation_data:
                    from schemas.ivr import IVRFlow
                    flow = IVRFlow(**validation_data["flow"])
                    break

        if not flow:
            # Try to get flow from flow_designer step
            for step in reversed(state.steps):
                if step.agent_name == "flow_designer" and step.status == "completed":
                    flow_data = step.output
                    if flow_data:
                        from schemas.ivr import IVRFlow
                        flow = IVRFlow(**flow_data)
                        break

        if not flow:
            logger.error(f"[{session_id}] No flow found to retry optimization")
            state.status = "error"
            return state

        # Remove the failed optimizer step
        state.steps = [s for s in state.steps if not (s.agent_name == "optimizer" and s.status == "error")]
        state.status = "running"
        state.retry_available = False

        try:
            # Retry optimization
            await self._run_agent_step(
                state, "optimizer",
                self.agents["optimizer"].optimize,
                flow
            )

            # Get optimized flow
            optimization_data = state.steps[-1].output
            from schemas.ivr import OptimizationResult
            optimization = OptimizationResult(**optimization_data)
            flow = optimization.optimized_flow

            # Continue with export
            logger.info(f"[{session_id}] Step 5/5: Export (after retry)")
            requirements_data = state.steps[0].output
            from schemas.ivr import RequirementAnalysis
            requirements = RequirementAnalysis(**requirements_data)

            await self._run_agent_step(
                state, "exporter",
                self.agents["exporter"].export,
                flow,
                requirements.business_type,
                requirements.language
            )
            logger.info(f"[{session_id}] Export completed (after retry)")

            # Get final config
            config_data = state.steps[-1].output
            from schemas.ivr import IVRConfig
            final_config = IVRConfig(**config_data)

            state.final_output = final_config
            state.status = "completed"
            state.current_step = len(state.steps)
            logger.info(f"[{session_id}] Pipeline completed after retry!")

        except Exception as e:
            logger.error(f"[{session_id}] Retry failed: {str(e)}")
            logger.error(f"[{session_id}] Traceback: {traceback.format_exc()}")
            state.status = "optimization_failed"
            state.retry_available = True
            # Add error step
            error_step = AgentStep(
                agent_name="optimizer",
                status="error",
                output={"error": str(e), "traceback": traceback.format_exc(), "retry_failed": True},
                logs=[f"[{get_timestamp()}] [optimizer] Retry failed: {str(e)}"],
                timestamp=get_timestamp()
            )
            state.steps.append(error_step)

        return state

    async def _run_agent_step_with_recovery(
        self,
        state: PipelineState,
        agent_name: str,
        agent_func,
        *args
    ) -> bool:
        """
        Run agent step with recovery option. Returns True if successful, False if failed.
        """
        try:
            await self._run_agent_step(state, agent_name, agent_func, *args)
            return True
        except Exception as e:
            logger.error(f"[{state.session_id}] {agent_name} step failed: {str(e)}")
            # Don't re-raise - let caller handle recovery
            return False
    
    async def _run_agent_step(
        self,
        state: PipelineState,
        agent_name: str,
        agent_func,
        *args
    ):
        """Run a single agent step and add to state."""
        logger.info(f"[{state.session_id}] Running agent: {agent_name}")
        step_start = AgentStep(
            agent_name=agent_name,
            status="running",
            output=None,
            logs=[f"[{get_timestamp()}] [{agent_name}] Starting execution..."],
            timestamp=get_timestamp()
        )
        state.steps.append(step_start)
        state.current_step = len(state.steps)
        
        try:
            # Execute agent with timeout
            logger.debug(f"[{state.session_id}] {agent_name}: calling agent function")
            result = await asyncio.wait_for(agent_func(*args), timeout=120.0)
            logger.debug(f"[{state.session_id}] {agent_name}: agent function returned")
            
            # Update step with result
            step_complete = AgentStep(
                agent_name=agent_name,
                status="completed",
                output=result.model_dump(),
                logs=result.model_dump().get("logs", [f"[{get_timestamp()}] [{agent_name}] Completed successfully"]),
                timestamp=get_timestamp()
            )
            
            # Replace running step with completed
            state.steps[-1] = step_complete
            logger.info(f"[{state.session_id}] {agent_name}: completed successfully")
            
        except asyncio.TimeoutError:
            error_msg = f"Agent {agent_name} timed out after 120 seconds"
            logger.error(f"[{state.session_id}] {agent_name}: timeout error")
            # Update step with timeout error
            step_error = AgentStep(
                agent_name=agent_name,
                status="error",
                output={"error": error_msg, "type": "timeout"},
                logs=[f"[{get_timestamp()}] [{agent_name}] Error: {error_msg}"],
                timestamp=get_timestamp()
            )
            state.steps[-1] = step_error
            raise Exception(error_msg)
        except Exception as e:
            logger.error(f"[{state.session_id}] {agent_name}: error - {str(e)}")
            logger.error(f"[{state.session_id}] {agent_name}: traceback - {traceback.format_exc()}")
            # Update step with error
            step_error = AgentStep(
                agent_name=agent_name,
                status="error",
                output={"error": str(e), "traceback": traceback.format_exc()},
                logs=[f"[{get_timestamp()}] [{agent_name}] Error: {str(e)}"],
                timestamp=get_timestamp()
            )
            state.steps[-1] = step_error
            raise
    
    def get_session(self, session_id: str) -> Optional[PipelineState]:
        """Get pipeline state by session ID."""
        return self.active_sessions.get(session_id)
    
    def get_session_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a session."""
        state = self.active_sessions.get(session_id)
        if not state:
            return None

        current_step_name = "complete" if state.status == "completed" else (
            state.steps[-1].agent_name if state.steps else "starting"
        )

        # Collect all logs
        all_logs = []
        for step in state.steps:
            all_logs.extend(step.logs)

        # Check for retry availability
        retry_available = getattr(state, 'retry_available', False)
        retry_step = getattr(state, 'retry_step', None)

        return {
            "session_id": session_id,
            "status": state.status,
            "current_step": current_step_name,
            "progress": (len(state.steps) / 5) * 100,
            "total_steps": len(state.steps),
            "logs": all_logs[-20:],  # Last 20 logs
            "retry_available": retry_available,
            "retry_step": retry_step
        }

    def get_validation_issues(self, session_id: str) -> Optional[List[Dict[str, Any]]]:
        """Get detailed validation issues for a session."""
        state = self.active_sessions.get(session_id)
        if not state:
            return None

        # Find validation step
        for step in state.steps:
            if step.agent_name == "validator" and step.status == "completed":
                output = step.output
                if output and "issues_found" in output:
                    return output["issues_found"]

        return []


# Singleton instance
_pipeline_instance: Optional[IVRPipeline] = None


def get_pipeline() -> IVRPipeline:
    """Get or create pipeline singleton."""
    global _pipeline_instance
    if _pipeline_instance is None:
        _pipeline_instance = IVRPipeline()
    return _pipeline_instance


async def run_ivr_pipeline(
    input_text: str,
    filename: Optional[str] = None,
    session_id: Optional[str] = None
) -> PipelineState:
    """Convenience function to run pipeline."""
    pipeline = get_pipeline()
    return await pipeline.run_pipeline(input_text, filename, session_id)
