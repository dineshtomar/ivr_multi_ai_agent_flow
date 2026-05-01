"""Agent 4: Optimization Agent - Improves IVR flows for better UX and voice clarity."""

import json
import logging
from typing import Any, Dict, List, Optional

from agents.base import BaseIVRAgent
from agents.prompts import (
    OPTIMIZATION_AGENT_SYSTEM,
    OPTIMIZATION_AGENT_HUMAN,
    AGENT_EXECUTION_PROMPT
)
from schemas.ivr import OptimizationResult, OptimizationChange, IVRFlow

logger = logging.getLogger(__name__)


class OptimizationAgent(BaseIVRAgent):
    """
    Optimizes IVR flows for:
    - Voice clarity
    - Menu structure
    - Error handling
    - User experience
    """
    
    def __init__(self):
        super().__init__(
            agent_name="OptimizationAgent",
            output_schema=OptimizationResult,
            max_retries=2
        )
    
    def _build_prompt(self, input_data: Dict[str, Any]) -> Dict[str, str]:
        """Build prompts for optimization."""
        if not input_data:
            raise ValueError("input_data is None or empty")
        if not isinstance(input_data, dict):
            raise ValueError(f"input_data must be dict, got {type(input_data)}")
        
        flow = input_data.get("flow", {})
        
        schema_info = """
Output must be valid JSON matching this OptimizationResult schema:
{
  "optimized_flow": {
    // Complete optimized IVRFlow object
    "name": "...",
    "description": "...",
    "start_node": "...",
    "nodes": [...],
    "metadata": {}
  },
  "changes_made": [
    {
      "change_type": "voice_clarity|menu_structure|error_handling|ux_improvement",
      "node_id": "affected_node_id or null",
      "original": "original state (optional)",
      "optimized": "new state",
      "reason": "explanation of change"
    }
  ],
  "voice_improvements": [
    "Description of voice message improvements made"
  ]
}

OPTIMIZATION PRIORITIES:
1. Make voice messages conversational and clear
2. Ensure retry logic is present after all menus
3. Ensure exit option is available
4. Add fallback after 2 invalid attempts
5. Order menu options by priority/frequency
6. Use action-oriented language
"""
        
        system_prompt = AGENT_EXECUTION_PROMPT.format(
            agent_name=self.agent_name,
            task_description="Optimize IVR flow for voice clarity, UX, and best practices"
        ) + "\n\n" + OPTIMIZATION_AGENT_SYSTEM + "\n\n" + schema_info
        
        human_prompt = OPTIMIZATION_AGENT_HUMAN.format(
            flow_json=json.dumps(flow, indent=2)
        )
        
        return {
            "system": system_prompt,
            "human": human_prompt
        }
    
    async def optimize(self, flow: IVRFlow) -> OptimizationResult:
        """
        Main entry point for optimization.
        
        Args:
            flow: IVR flow to optimize
            
        Returns:
            OptimizationResult with improved flow and change log
        """
        if not flow:
            raise ValueError("flow is None")
        
        logger.info(f"[{self.agent_name}] Starting optimization for flow: {flow.name}")
        logger.info(f"[{self.agent_name}] Input flow: {len(flow.nodes)} nodes, start_node: {flow.start_node}")
        
        self._log("Starting optimization analysis...")
        
        # Pre-check for missing elements
        flow_dict = flow.model_dump()
        if not flow_dict:
            raise ValueError("flow.model_dump() returned None or empty")
        pre_changes = self._pre_optimize_check(flow_dict)
        logger.info(f"[{self.agent_name}] Pre-optimization check found {len(pre_changes)} potential changes")
        
        input_data = {"flow": flow_dict}
        
        logger.info(f"[{self.agent_name}] Calling LLM for optimization...")
        output, logs = await self.execute(input_data)
        
        # Merge pre-check changes
        if pre_changes:
            output.changes_made = pre_changes + list(output.changes_made)
            self._log(f"Applied {len(pre_changes)} pre-optimization fixes")
            logger.info(f"[{self.agent_name}] Applied {len(pre_changes)} pre-optimization fixes")
        
        self._log(f"Optimization complete: {len(output.changes_made)} changes made")
        self._log(f"Voice improvements: {len(output.voice_improvements)} items")
        
        # Log optimized flow details
        optimized_flow = output.optimized_flow
        logger.info(f"[{self.agent_name}] Optimization complete - output flow: {optimized_flow.name}")
        logger.info(f"[{self.agent_name}] Output flow: {len(optimized_flow.nodes)} nodes, start_node: {optimized_flow.start_node}")
        logger.info(f"[{self.agent_name}] Total changes: {len(output.changes_made)}, Voice improvements: {len(output.voice_improvements)}")
        
        # Log each change
        for i, change in enumerate(output.changes_made[:5], 1):  # Log first 5
            logger.info(f"[{self.agent_name}] Change {i}: [{change.change_type}] {change.node_id} - {change.reason}")
        if len(output.changes_made) > 5:
            logger.info(f"[{self.agent_name}] ... and {len(output.changes_made) - 5} more changes")
        
        return output
    
    def _pre_optimize_check(self, flow: Dict) -> List[OptimizationChange]:
        """Check and flag basic optimization opportunities."""
        changes = []
        nodes = flow.get("nodes", [])
        
        # Check for missing exit option
        has_exit = any(n.get("type") == "exit" for n in nodes)
        if not has_exit:
            changes.append(OptimizationChange(
                change_type="error_handling",
                node_id=None,
                original="No exit option in flow",
                optimized="Added exit node",
                reason="Users need a clear way to end the call"
            ))
        
        # Check for missing retry nodes
        menu_nodes = [n for n in nodes if n.get("type") == "menu"]
        retry_nodes = [n for n in nodes if n.get("type") == "retry"]
        
        if len(retry_nodes) < len(menu_nodes):
            changes.append(OptimizationChange(
                change_type="error_handling",
                node_id=None,
                original=f"Only {len(retry_nodes)} retry nodes for {len(menu_nodes)} menus",
                optimized="Add retry node after each menu",
                reason="Every menu needs retry logic for invalid input"
            ))
        
        # Check message clarity
        for node in nodes:
            message = node.get("message", "")
            
            # Check for overly long messages
            if len(message) > 200:
                changes.append(OptimizationChange(
                    change_type="voice_clarity",
                    node_id=node.get("id"),
                    original=f"Long message ({len(message)} chars)",
                    optimized="Split into shorter segments",
                    reason="Voice messages should be under 20 seconds"
                ))
            
            # Check for digits instead of spelled numbers
            import re
            if re.search(r'\b\d\b', message):
                changes.append(OptimizationChange(
                    change_type="voice_clarity",
                    node_id=node.get("id"),
                    original="Uses digit characters",
                    optimized="Spell out numbers (e.g., 'one' instead of '1')",
                    reason="Voice systems pronounce spelled numbers more clearly"
                ))
        
        return changes


# Convenience function
async def optimize_flow(flow: IVRFlow) -> OptimizationResult:
    """Standalone function to optimize IVR flow."""
    agent = OptimizationAgent()
    return await agent.optimize(flow)
