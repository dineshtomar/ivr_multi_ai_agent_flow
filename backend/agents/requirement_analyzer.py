"""Agent 1: Requirement Analyzer - Extracts structured requirements from input text."""

import json
import logging
from typing import Any, Dict, Optional

from agents.base import BaseIVRAgent
from agents.prompts import (
    REQUIREMENT_ANALYZER_SYSTEM,
    REQUIREMENT_ANALYZER_HUMAN,
    AGENT_EXECUTION_PROMPT
)
from schemas.ivr import RequirementAnalysis

logger = logging.getLogger(__name__)


class RequirementAnalyzerAgent(BaseIVRAgent):
    """
    Analyzes input text (prompt or parsed document) and extracts:
    - business_type
    - intents
    - tone
    - language
    - key_entities
    """
    
    def __init__(self):
        super().__init__(
            agent_name="RequirementAnalyzer",
            output_schema=RequirementAnalysis,
            max_retries=2
        )
    
    def _build_prompt(self, input_data: Dict[str, Any]) -> Dict[str, str]:
        """Build prompts for requirement analysis."""
        if not input_data:
            raise ValueError("input_data is None or empty")
        if not isinstance(input_data, dict):
            raise ValueError(f"input_data must be dict, got {type(input_data)}")
        
        input_text = input_data.get("input_text", "")
        filename = input_data.get("filename")
        
        logger.info(f"[{self.agent_name}] Building prompt - input length: {len(input_text)}, filename: {filename}")
        
        # Add context if document was uploaded
        if filename:
            input_text = f"[Document: {filename}]\n\n{input_text}"
            logger.info(f"[{self.agent_name}] Added document context from {filename}")
        
        # Schema information for the LLM
        schema_info = """
Output must be valid JSON matching this schema:
{
  "is_valid_input": true|false,
  "validation_message": "string or null",
  "business_type": "e-commerce|healthcare|banking|telecom|education|travel|support|general",
  "intents": ["intent1", "intent2", ...],
  "tone": "professional|friendly|casual|formal",
  "language": "en|es|fr|de|hi|zh|ja",
  "key_entities": ["entity1", "entity2", ...],
  "additional_notes": "optional string"
}

IMPORTANT: First validate if the input is business/IVR-related. If not, set is_valid_input to false and provide a helpful validation_message.
"""
        
        system_prompt = AGENT_EXECUTION_PROMPT.format(
            agent_name=self.agent_name,
            task_description="Analyze input text and extract structured requirements for IVR design"
        ) + "\n\n" + REQUIREMENT_ANALYZER_SYSTEM + "\n\n" + schema_info
        
        human_prompt = REQUIREMENT_ANALYZER_HUMAN.format(input_text=input_text)
        
        return {
            "system": system_prompt,
            "human": human_prompt
        }
    
    async def analyze(self, input_text: str, filename: Optional[str] = None) -> RequirementAnalysis:
        """
        Main entry point for requirement analysis.
        
        Args:
            input_text: Raw text to analyze
            filename: Optional filename if from document
            
        Returns:
            RequirementAnalysis object
        """
        logger.info(f"[{self.agent_name}] Starting analysis - text length: {len(input_text)}, filename: {filename}")
        
        input_data = {
            "input_text": input_text,
            "filename": filename
        }
        
        output, logs = await self.execute(input_data)
        
        # Log detailed results
        self._log(f"Extracted {len(output.intents)} intents: {output.intents}")
        self._log(f"Business type: {output.business_type}, Tone: {output.tone}, Language: {output.language}")
        self._log(f"Key entities: {output.key_entities}")
        
        logger.info(f"[{self.agent_name}] Analysis complete - business_type: {output.business_type}, "
                   f"intents: {len(output.intents)}, tone: {output.tone}, language: {output.language}")
        logger.info(f"[{self.agent_name}] Intents: {output.intents}")
        logger.info(f"[{self.agent_name}] Key entities: {output.key_entities}")
        
        return output


# Convenience function for direct usage
async def analyze_requirements(input_text: str, filename: Optional[str] = None) -> RequirementAnalysis:
    """Standalone function to analyze requirements."""
    agent = RequirementAnalyzerAgent()
    return await agent.analyze(input_text, filename)
