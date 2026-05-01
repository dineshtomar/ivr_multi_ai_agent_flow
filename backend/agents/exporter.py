"""Agent 5: Exporter Agent - Converts flow to production-ready JSON config."""

import json
import logging
from datetime import datetime
from typing import Any, Dict, List

from agents.base import BaseIVRAgent
from agents.prompts import (
    EXPORTER_AGENT_SYSTEM,
    EXPORTER_AGENT_HUMAN,
    AGENT_EXECUTION_PROMPT
)
from schemas.ivr import IVRConfig, IVRFlow

logger = logging.getLogger(__name__)


class ExporterAgent(BaseIVRAgent):
    """
    Exports optimized IVR flow to production-ready configuration.
    Generates Twilio-like JSON structure with training samples.
    """
    
    def __init__(self):
        super().__init__(
            agent_name="ExporterAgent",
            output_schema=IVRConfig,
            max_retries=2
        )
    
    def _build_prompt(self, input_data: Dict[str, Any]) -> Dict[str, str]:
        """Build prompts for export."""
        if not input_data:
            raise ValueError("input_data is None or empty")
        if not isinstance(input_data, dict):
            raise ValueError(f"input_data must be dict, got {type(input_data)}")
        
        flow = input_data.get("flow", {})
        business_type = input_data.get("business_type", "general")
        language = input_data.get("language", "en")
        
        schema_info = """
Output must be valid JSON matching this IVRConfig schema:
{
  "version": "1.0",
  "flow": {
    // Complete IVRFlow object
    "name": "...",
    "description": "...",
    "start_node": "...",
    "nodes": [...],
    "metadata": {}
  },
  "config": {
    "tasks": [
      {
        "uniqueName": "intent_name",
        "actions": [
          {"say": "message"},
          {"listen": true}
        ],
        "samples": [
          "natural language phrase 1",
          "natural language phrase 2"
        ]
      }
    ],
    "default": {
      "actions": [{"say": "welcome message"}, {"listen": true}]
    },
    "styling": {
      "voice": "Polly.Joanna",
      "language": "en-US"
    }
  },
  "business_rules_applied": [
    "Max 5 options per menu",
    "Max 3 depth levels",
    "Retry logic included",
    "Exit option included",
    "Fallback after 2 invalid attempts"
  ],
  "export_timestamp": "2024-01-15T10:30:00Z"
}

Generate 5-10 natural language samples per intent for training.
"""
        
        system_prompt = AGENT_EXECUTION_PROMPT.format(
            agent_name=self.agent_name,
            task_description="Export IVR flow to production-ready JSON configuration"
        ) + "\n\n" + EXPORTER_AGENT_SYSTEM + "\n\n" + schema_info
        
        human_prompt = EXPORTER_AGENT_HUMAN.format(
            flow_json=json.dumps(flow, indent=2),
            business_type=business_type,
            language=language
        )
        
        return {
            "system": system_prompt,
            "human": human_prompt
        }
    
    async def export(self, flow: IVRFlow, business_type: str = "general", language: str = "en") -> IVRConfig:
        """
        Main entry point for export.
        
        Args:
            flow: Optimized IVR flow
            business_type: Business type for context
            language: Language code
            
        Returns:
            IVRConfig with complete production configuration
        """
        if not flow:
            raise ValueError("flow is None")
        
        logger.info(f"[{self.agent_name}] Starting export for flow: {flow.name}")
        logger.info(f"[{self.agent_name}] Input: {len(flow.nodes)} nodes, business_type={business_type}, language={language}")
        
        self._log(f"Starting export for flow: {flow.name}")
        
        flow_dict = flow.model_dump()
        if not flow_dict:
            raise ValueError("flow.model_dump() returned None or empty")
        
        input_data = {
            "flow": flow_dict,
            "business_type": business_type,
            "language": language
        }
        
        logger.info(f"[{self.agent_name}] Calling LLM for export...")
        output, logs = await self.execute(input_data)
        
        # Enhance with additional metadata
        config = self._enhance_config(output, flow, business_type)
        
        tasks_count = len(config.config.get('tasks', []))
        self._log(f"Export complete: {tasks_count} tasks generated")
        logger.info(f"[{self.agent_name}] Export complete: {tasks_count} tasks, version={config.version}")
        logger.info(f"[{self.agent_name}] Config timestamp: {config.export_timestamp}")
        logger.info(f"[{self.agent_name}] Business rules applied: {len(config.business_rules_applied)}")
        
        return config
    
    def _enhance_config(self, config: IVRConfig, flow: IVRFlow, business_type: str) -> IVRConfig:
        """Enhance config with additional computed fields."""
        # Ensure timestamp is set
        if not config.export_timestamp:
            config.export_timestamp = datetime.utcnow().isoformat() + "Z"
        
        # Ensure version is set
        if not config.version:
            config.version = "1.0"
        
        # Ensure business rules are documented
        if not config.business_rules_applied:
            config.business_rules_applied = [
                "Max 5 options per menu - ENFORCED",
                "Max 3 depth levels - ENFORCED",
                "Retry logic included - ENFORCED",
                "Exit option included - ENFORCED",
                "Fallback after 2 invalid attempts - ENFORCED"
            ]
        
        # Add computed metadata to flow
        if not config.flow.metadata:
            config.flow.metadata = {}
        
        config.flow.metadata.update({
            "total_nodes": len(flow.nodes),
            "menu_nodes": len([n for n in flow.nodes if n.type == "menu"]),
            "action_nodes": len([n for n in flow.nodes if n.type == "action"]),
            "exit_nodes": len([n for n in flow.nodes if n.type == "exit"]),
            "business_type": business_type
        })
        
        return config
    
    def generate_twilio_config(self, flow: IVRFlow) -> Dict[str, Any]:
        """Generate Twilio-like configuration structure."""
        tasks = []
        
        # Generate tasks from menu nodes
        for node in flow.nodes:
            if node.type == "menu":
                # Create task for this menu
                samples = self._generate_samples_for_menu(node)
                
                task = {
                    "uniqueName": node.id,
                    "actions": [
                        {"say": node.message},
                        {"listen": True}
                    ],
                    "samples": samples
                }
                tasks.append(task)
            
            elif node.type == "action":
                task = {
                    "uniqueName": node.id,
                    "actions": [
                        {"say": node.message},
                        {"run_function": node.action} if node.action else {"say": "Processing..."}
                    ],
                    "samples": []
                }
                tasks.append(task)
        
        # Add default/welcome task
        start_node = next((n for n in flow.nodes if n.id == flow.start_node), None)
        welcome_message = start_node.message if start_node else "Welcome to our service."
        
        return {
            "tasks": tasks,
            "default": {
                "actions": [
                    {"say": welcome_message},
                    {"redirect": {"task": flow.start_node}}
                ]
            },
            "styling": {
                "voice": "Polly.Joanna",
                "language": "en-US"
            }
        }
    
    def _generate_samples_for_menu(self, node) -> List[str]:
        """Generate natural language samples for a menu node."""
        samples = []
        
        # Generate samples based on options
        if node.options:
            for opt in node.options:
                label = opt.get("label", "")
                key = opt.get("key", "")
                
                # Generate variations
                samples.append(f"I want to {label.lower()}")
                samples.append(f"{label}")
                samples.append(f"Help me with {label.lower()}")
                
                if key.isdigit():
                    samples.append(f"Press {key}")
                    samples.append(f"Option {key}")
        
        # Add general navigation samples
        samples.extend([
            "Main menu",
            "Go back",
            "Start over",
            "Help"
        ])
        
        return list(set(samples))  # Remove duplicates


# Convenience function
async def export_flow(flow: IVRFlow, business_type: str = "general", language: str = "en") -> IVRConfig:
    """Standalone function to export IVR flow."""
    agent = ExporterAgent()
    return await agent.export(flow, business_type, language)
