"""Agent 3: Validation Agent - Validates IVR flows against business rules."""

import json
import logging
from typing import Any, Dict, List, Optional, Set

from agents.base import BaseIVRAgent
from agents.prompts import (
    VALIDATION_AGENT_SYSTEM,
    VALIDATION_AGENT_HUMAN,
    AGENT_EXECUTION_PROMPT
)
from schemas.ivr import ValidationResult, ValidationIssue, IVRFlow, IVRNode
from utils.helpers import validate_ivr_rules

logger = logging.getLogger(__name__)


class ValidationAgent(BaseIVRAgent):
    """
    Validates IVR flows against business rules and best practices.
    Can auto-correct issues where possible.
    """
    
    def __init__(self):
        super().__init__(
            agent_name="ValidationAgent",
            output_schema=ValidationResult,
            max_retries=2
        )
    
    def _build_prompt(self, input_data: Dict[str, Any]) -> Dict[str, str]:
        """Build prompts for validation."""
        if not input_data:
            raise ValueError("input_data is None or empty")
        if not isinstance(input_data, dict):
            raise ValueError(f"input_data must be dict, got {type(input_data)}")
        
        flow = input_data.get("flow", {})
        
        logger.info(f"[{self.agent_name}] Building prompt for flow: {flow.get('name', 'Unnamed')}")
        logger.info(f"[{self.agent_name}] Flow has {len(flow.get('nodes', []))} nodes, start_node: {flow.get('start_node')}")
        
        schema_info = """
Output must be valid JSON matching this ValidationResult schema:
{
  "validation_status": "passed|failed|needs_fixes",
  "issues_found": [
    {
      "severity": "error|warning|info",
      "node_id": "node_id or null",
      "message": "issue description",
      "suggestion": "how to fix"
    }
  ],
  "corrected_flow": {
    "name": "Flow name",
    "description": "Flow description",
    "start_node": "ID of the starting node (REQUIRED - must match a node's id)",
    "nodes": [...],
    "metadata": {}
  }
}

IMPORTANT:
- If validation_status is "passed", issues_found should be empty or only contain info/warning
- If validation_status is "failed", you MUST provide corrected_flow with fixes
- corrected_flow MUST include ALL required fields: name, description, start_node, and nodes array
- start_node is REQUIRED and must be the id of one of the nodes in the nodes array
- corrected_flow should include ALL nodes, not just changed ones
"""
        
        system_prompt = AGENT_EXECUTION_PROMPT.format(
            agent_name=self.agent_name,
            task_description="Validate IVR flow against business rules and provide corrections"
        ) + "\n\n" + VALIDATION_AGENT_SYSTEM + "\n\n" + schema_info
        
        human_prompt = VALIDATION_AGENT_HUMAN.format(
            flow_name=flow.get("name", "Unnamed Flow"),
            flow_description=flow.get("description", ""),
            nodes_json=json.dumps(flow.get("nodes", []), indent=2)
        )
        
        return {
            "system": system_prompt,
            "human": human_prompt
        }
    
    async def validate(self, flow: IVRFlow) -> ValidationResult:
        """
        Main entry point for validation.
        
        Args:
            flow: IVR flow to validate
            
        Returns:
            ValidationResult with status and any issues
        """
        if not flow:
            raise ValueError("flow is None")
        
        # Pre-validate with programmatic checks
        self._log("Running programmatic validation checks...")
        pre_issues = self._pre_validate(flow)
        
        flow_dict = flow.model_dump()
        if not flow_dict:
            raise ValueError("flow.model_dump() returned None or empty")
        
        input_data = {"flow": flow_dict}
        
        logger.info(f"[{self.agent_name}] Calling LLM for validation...")
        output, logs = await self.execute(input_data)
        logger.info(f"[{self.agent_name}] LLM validation complete - status: {output.validation_status}")
        
        # Merge pre-validation issues
        all_issues = pre_issues + list(output.issues_found)
        
        # Re-evaluate status based on merged issues
        has_errors = any(i.severity == "error" for i in all_issues)
        has_warnings = any(i.severity == "warning" for i in all_issues)
        
        if has_errors:
            final_status = "failed"
        elif has_warnings or output.validation_status == "needs_fixes":
            final_status = "needs_fixes"
        else:
            final_status = "passed"
        
        self._log(f"Validation status: {final_status}")
        self._log(f"Issues found: {len(all_issues)} total")
        
        # Log all issues
        for issue in all_issues:
            self._log(f"  - [{issue.severity}] {issue.node_id}: {issue.message}")
        
        # Use corrected flow if available, otherwise original
        if output.corrected_flow:
            final_flow = output.corrected_flow
            self._log(f"Using corrected flow from LLM: {len(final_flow.nodes)} nodes")
            logger.info(f"[{self.agent_name}] Using corrected flow from LLM: {len(final_flow.nodes)} nodes, start_node: {final_flow.start_node}")
        else:
            final_flow = flow
            self._log("No corrected flow from LLM, using original")
            logger.info(f"[{self.agent_name}] No corrected flow from LLM, using original")
        
        logger.info(f"[{self.agent_name}] Final validation status: {final_status}, issues: {len(all_issues)}")
        
        return ValidationResult(
            validation_status=final_status,
            issues_found=all_issues,
            corrected_flow=final_flow
        )
    
    def _pre_validate(self, flow: IVRFlow) -> List[ValidationIssue]:
        """Run programmatic validation checks."""
        logger.info(f"[{self.agent_name}] Running pre-validation checks on flow: {flow.name}")
        logger.info(f"[{self.agent_name}] Flow details: {len(flow.nodes)} nodes, start_node: {flow.start_node}")
        
        issues = []
        flow_dict = flow.model_dump()
        
        # Use helper validation
        logger.info(f"[{self.agent_name}] Running IVR rules validation...")
        rule_issues = validate_ivr_rules(flow_dict)
        logger.info(f"[{self.agent_name}] Rules validation found {len(rule_issues)} issues")
        
        for issue in rule_issues:
            issues.append(ValidationIssue(**issue))
        
        # Check node ID uniqueness
        node_ids = [n.id for n in flow.nodes]
        if len(node_ids) != len(set(node_ids)):
            issues.append(ValidationIssue(
                severity="error",
                node_id=None,
                message="Duplicate node IDs found",
                suggestion="Ensure all node IDs are unique"
            ))
        
        # Check all option next_nodes exist
        for node in flow.nodes:
            if node.options:
                for opt in node.options:
                    next_id = opt.get("next_node")
                    if next_id and next_id not in node_ids:
                        issues.append(ValidationIssue(
                            severity="error",
                            node_id=node.id,
                            message=f"Option references non-existent node: {next_id}",
                            suggestion="Create the missing node or update the reference"
                        ))
        
        return issues
    
    def _find_max_depth(self, flow: IVRFlow) -> int:
        """Calculate maximum depth of IVR tree."""
        nodes_dict = {n.id: n for n in flow.nodes}
        
        def get_depth(node_id: str, visited: Set[str]) -> int:
            if node_id in visited or node_id not in nodes_dict:
                return 0
            
            visited.add(node_id)
            node = nodes_dict[node_id]
            
            max_depth = 0
            if node.options:
                for opt in node.options:
                    next_id = opt.get("next_node")
                    if next_id:
                        depth = get_depth(next_id, visited.copy())
                        max_depth = max(max_depth, depth)
            
            if node.next_node:
                depth = get_depth(node.next_node, visited.copy())
                max_depth = max(max_depth, depth)
            
            return 1 + max_depth
        
        return get_depth(flow.start_node, set())


# Convenience function
async def validate_flow(flow: IVRFlow) -> ValidationResult:
    """Standalone function to validate IVR flow."""
    agent = ValidationAgent()
    return await agent.validate(flow)
