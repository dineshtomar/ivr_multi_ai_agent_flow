"""Agent 2: Flow Designer - Creates IVR flow structure from requirements."""

import json
import logging
from typing import Any, Dict, Optional

from agents.base import BaseIVRAgent
from agents.prompts import (
    FLOW_DESIGNER_SYSTEM,
    FLOW_DESIGNER_HUMAN,
    AGENT_EXECUTION_PROMPT
)
from schemas.ivr import IVRFlow, IVRNode, RequirementAnalysis

logger = logging.getLogger(__name__)


class FlowDesignerAgent(BaseIVRAgent):
    """
    Designs IVR flow structure based on analyzed requirements.
    Creates nodes, menus, actions, and navigation logic.
    """
    
    def __init__(self):
        super().__init__(
            agent_name="FlowDesigner",
            output_schema=IVRFlow,
            max_retries=2
        )
    
    def _build_prompt(self, input_data: Dict[str, Any]) -> Dict[str, str]:
        """Build prompts for flow design."""
        if not input_data:
            raise ValueError("input_data is None or empty")
        if not isinstance(input_data, dict):
            raise ValueError(f"input_data must be dict, got {type(input_data)}")
        
        requirements = input_data.get("requirements", {})
        
        # Extract fields with defaults
        business_type = requirements.get("business_type", "general")
        intents = requirements.get("intents", [])
        tone = requirements.get("tone", "professional")
        language = requirements.get("language", "en")
        key_entities = requirements.get("key_entities", [])
        additional_notes = requirements.get("additional_notes", "")
        
        logger.info(f"[{self.agent_name}] Building prompt with requirements: "
                   f"business_type={business_type}, intents={len(intents)}, tone={tone}, language={language}")
        
        # Schema information
        schema_info = """
Output must be valid JSON matching this IVRFlow schema:
{
  "name": "flow name",
  "description": "flow description",
  "start_node": "welcome",
  "nodes": [
    {
      "id": "unique_id",
      "type": "menu|action|transfer|exit|retry|fallback",
      "message": "Voice message to speak",
      "options": [
        {"key": "1", "label": "Option 1", "next_node": "node_id"},
        {"key": "2", "label": "Option 2", "next_node": "node_id"}
      ],
      "action": "action_type (for action nodes)",
      "destination": "department (for transfer nodes)",
      "next_node": "next_id (for non-menu flows)",
      "retry_count": 2
    }
  ],
  "metadata": {}
}

CRITICAL RULES:
1. Each menu node MUST have 3-5 options (never more than 5)
2. Include options for: speak to agent, exit, main menu
3. Add retry nodes after invalid input
4. Add fallback nodes after 2 retries
5. Max depth should be 3 levels or less
"""
        
        system_prompt = AGENT_EXECUTION_PROMPT.format(
            agent_name=self.agent_name,
            task_description="Design complete IVR flow structure based on requirements"
        ) + "\n\n" + FLOW_DESIGNER_SYSTEM + "\n\n" + schema_info
        
        human_prompt = FLOW_DESIGNER_HUMAN.format(
            business_type=business_type,
            intents=json.dumps(intents),
            tone=tone,
            language=language,
            key_entities=json.dumps(key_entities),
            additional_notes=additional_notes or "None"
        )
        
        return {
            "system": system_prompt,
            "human": human_prompt
        }
    
    async def design(self, requirements: RequirementAnalysis) -> IVRFlow:
        """
        Main entry point for flow design.
        
        Args:
            requirements: Analyzed requirements
            
        Returns:
            IVRFlow object
        """
        if not requirements:
            raise ValueError("requirements is None")
        
        logger.info(f"[{self.agent_name}] Starting flow design for business_type: {requirements.business_type}")
        logger.info(f"[{self.agent_name}] Requirements: {len(requirements.intents)} intents, tone={requirements.tone}")
        
        req_dict = requirements.model_dump()
        if not req_dict:
            raise ValueError("requirements.model_dump() returned None or empty")
        
        input_data = {"requirements": req_dict}
        
        output, logs = await self.execute(input_data)
        
        # Log detailed results
        self._log(f"Designed flow '{output.name}' with {len(output.nodes)} nodes")
        self._log(f"Start node: {output.start_node}")
        
        # Log node breakdown
        node_types = {}
        for node in output.nodes:
            node_types[node.type] = node_types.get(node.type, 0) + 1
        self._log(f"Node breakdown: {node_types}")
        
        # Log node IDs for debugging
        node_ids = [n.id for n in output.nodes]
        logger.info(f"[{self.agent_name}] Flow '{output.name}' designed with {len(output.nodes)} nodes")
        logger.info(f"[{self.agent_name}] Start node: {output.start_node}")
        logger.info(f"[{self.agent_name}] Node IDs: {node_ids}")
        logger.info(f"[{self.agent_name}] Node type breakdown: {node_types}")
        
        # Validate structure
        structure_valid = self.validate_basic_structure(output)
        if not structure_valid:
            logger.warning(f"[{self.agent_name}] Flow structure validation found issues")
        else:
            logger.info(f"[{self.agent_name}] Flow structure validation passed")
        
        return output
    
    def validate_basic_structure(self, flow: IVRFlow) -> bool:
        """Quick validation of flow structure before passing to validator agent."""
        issues = []
        
        # Check for start node
        node_ids = {n.id for n in flow.nodes}
        logger.debug(f"[{self.agent_name}] Validating structure - node_ids: {node_ids}, start_node: {flow.start_node}")
        
        if flow.start_node not in node_ids:
            issues.append(f"Start node '{flow.start_node}' not found in nodes")
            logger.error(f"[{self.agent_name}] Structure error: Start node '{flow.start_node}' not in {node_ids}")
        
        # Check for orphaned nodes
        reachable = set()
        to_visit = [flow.start_node]
        while to_visit:
            current_id = to_visit.pop(0)
            if current_id in reachable:
                continue
            reachable.add(current_id)
            
            node = next((n for n in flow.nodes if n.id == current_id), None)
            if node and node.options:
                for opt in node.options:
                    next_node = opt.get("next_node")
                    if next_node and next_node not in reachable:
                        to_visit.append(next_node)
        
        orphaned = node_ids - reachable
        if orphaned:
            issues.append(f"Orphaned nodes found: {orphaned}")
            logger.warning(f"[{self.agent_name}] Orphaned nodes found: {orphaned}")
        
        if issues:
            for issue in issues:
                self._log(f"Structure issue: {issue}", "warning")
            return False
        
        return True


# Convenience function
async def design_flow(requirements: RequirementAnalysis) -> IVRFlow:
    """Standalone function to design IVR flow."""
    agent = FlowDesignerAgent()
    return await agent.design(requirements)
