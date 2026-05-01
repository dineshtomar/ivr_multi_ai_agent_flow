"""Base agent class with common functionality for all IVR agents."""

import json
import os
import re
import logging
import traceback
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Type, TypeVar
from datetime import datetime

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel

from schemas.ivr import AgentStep
from utils.helpers import format_agent_log, get_timestamp

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=BaseModel)


class BaseIVRAgent(ABC):
    """Base class for all IVR agents with structured output handling."""
    
    def __init__(self, agent_name: str, output_schema: Type[T], max_retries: int = 2):
        self.agent_name = agent_name
        self.output_schema = output_schema
        self.max_retries = max_retries
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.2,
            api_key=os.getenv("OPENAI_API_KEY"),
            max_tokens=4000,
            timeout=30,
            max_retries=2
        )
        self.logs: List[str] = []
    
    def _log(self, message: str, level: str = "info"):
        """Add log entry."""
        log_entry = format_agent_log(self.agent_name, message, level)
        self.logs.append(log_entry)
    
    def _clean_json_response(self, response: str) -> str:
        """Clean LLM response to extract valid JSON."""
        # Remove markdown code blocks
        response = response.strip()
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
        return response.strip()
    
    def _repair_json(self, text: str) -> str:
        """Attempt to repair common JSON issues from LLM output."""
        original = text.strip()
        
        # Fix 1: Remove trailing commas before closing brackets/braces
        # Pattern: , followed by } or ] (possibly with whitespace)
        text = re.sub(r',(\s*[}\]])', r'\1', text)
        
        # Fix 2: Remove trailing commas at the end of the string
        text = re.sub(r',\s*$', '', text)
        
        # Fix 3: Close unclosed strings (find odd number of unescaped quotes)
        # Simple approach: if we end with an open string, close it
        lines = text.split('\n')
        if lines:
            last_line = lines[-1]
            quote_count = last_line.count('"') - last_line.count('\\"')
            if quote_count % 2 == 1:
                # Odd number of quotes, likely unclosed string
                text = text + '"'
        
        # Fix 4: Balance braces and brackets
        open_braces = text.count('{') - text.count('}')
        open_brackets = text.count('[') - text.count(']')
        
        # Add closing braces/brackets if needed
        for _ in range(open_braces):
            text = text + '}'
        for _ in range(open_brackets):
            text = text + ']'
        
        # Fix 5: Remove any text after the outermost closing brace
        # Find the last complete JSON object
        brace_depth = 0
        last_valid_end = -1
        for i, char in enumerate(text):
            if char == '{':
                brace_depth += 1
            elif char == '}':
                brace_depth -= 1
                if brace_depth == 0:
                    last_valid_end = i
        
        if last_valid_end > 0:
            text = text[:last_valid_end + 1]
        
        if text != original:
            logger.info(f"[{self.agent_name}] JSON repaired - applied fixes for common issues")
            
        return text
    
    def _parse_output(self, response: str) -> Dict[str, Any]:
        """Parse and validate LLM output."""
        self._log("Cleaning LLM response...")
        logger.debug(f"[{self.agent_name}] Raw LLM response (first 500 chars): {response[:500]}...")
        
        cleaned = self._clean_json_response(response)
        self._log(f"Cleaned response length: {len(cleaned)} characters")
        logger.debug(f"[{self.agent_name}] Cleaned response: {cleaned[:500]}...")
        
        try:
            parsed = json.loads(cleaned)
            self._log(f"Successfully parsed JSON with {len(parsed)} top-level keys")
            logger.info(f"[{self.agent_name}] JSON parsed successfully, keys: {list(parsed.keys())}")
            return parsed
        except json.JSONDecodeError as e:
            self._log(f"JSON parse error: {str(e)} - attempting repair...", "warning")
            logger.warning(f"[{self.agent_name}] JSON parse error: {str(e)} - attempting repair...")
            
            # Attempt to repair the JSON
            try:
                repaired = self._repair_json(cleaned)
                parsed = json.loads(repaired)
                self._log(f"JSON repaired and parsed successfully with {len(parsed)} top-level keys")
                logger.info(f"[{self.agent_name}] JSON repaired and parsed successfully")
                return parsed
            except json.JSONDecodeError as e2:
                self._log(f"JSON repair failed: {str(e2)}", "error")
                logger.error(f"[{self.agent_name}] JSON repair failed: {str(e2)}")
                logger.error(f"[{self.agent_name}] Original response (first 1500 chars): {cleaned[:1500]}")
                raise
    
    def _validate_with_schema(self, data: Dict[str, Any]) -> T:
        """Validate parsed data against Pydantic schema."""
        self._log(f"Validating against schema: {self.output_schema.__name__}")
        logger.info(f"[{self.agent_name}] Validating against {self.output_schema.__name__}")
        logger.debug(f"[{self.agent_name}] Data to validate: {json.dumps(data, default=str)[:500]}...")
        
        try:
            validated = self.output_schema(**data)
            self._log(f"Schema validation passed: {self.output_schema.__name__}")
            logger.info(f"[{self.agent_name}] Schema validation successful")
            return validated
        except Exception as e:
            error_msg = str(e)
            self._log(f"Schema validation error: {error_msg}", "error")
            logger.error(f"[{self.agent_name}] Schema validation failed: {error_msg}")
            
            # Log specific missing fields
            if "Field required" in error_msg:
                logger.error(f"[{self.agent_name}] Missing required field in data: {list(data.keys())}")
            raise
    
    async def execute(self, input_data: Dict[str, Any]) -> tuple[T, List[str]]:
        """
        Execute agent with retry logic.
        Returns: (output, logs)
        """
        self.logs = []
        self._log(f"Starting {self.agent_name} execution")
        logger.info(f"[{self.agent_name}] Starting execution")
        
        attempt = 0
        last_error = None
        previous_attempt = None
        
        while attempt < self.max_retries:
            attempt += 1
            self._log(f"Attempt {attempt}/{self.max_retries}")
            
            try:
                # Get prompt for this attempt
                if attempt == 1:
                    prompt = self._build_prompt(input_data)
                    logger.debug(f"[{self.agent_name}] First attempt prompt built successfully")
                else:
                    logger.debug(f"[{self.agent_name}] Building retry prompt with error: {last_error[:100]}...")
                    prompt = self._build_retry_prompt(input_data, last_error, previous_attempt)
                    logger.debug(f"[{self.agent_name}] Retry prompt built successfully")
                
                # Validate prompt structure
                if not prompt:
                    raise ValueError(f"_build_prompt returned None for {self.agent_name}")
                if not isinstance(prompt, dict):
                    raise ValueError(f"_build_prompt returned {type(prompt)}, expected dict")
                if "system" not in prompt:
                    raise ValueError(f"_build_prompt missing 'system' key. Keys: {list(prompt.keys())}")
                
                # Execute LLM call
                messages = [{"role": "system", "content": prompt["system"]}]
                if prompt.get("human"):
                    messages.append({"role": "user", "content": prompt["human"]})
                
                self._log("Sending request to LLM...")
                logger.info(f"[{self.agent_name}] Sending request to LLM (attempt {attempt})")
                
                # Check if API key is configured
                if not os.getenv("OPENAI_API_KEY"):
                    logger.error(f"[{self.agent_name}] OPENAI_API_KEY not set!")
                    raise Exception("OPENAI_API_KEY environment variable not set")
                
                response = await self.llm.ainvoke(messages)
                response_text = response.content
                previous_attempt = response_text
                logger.debug(f"[{self.agent_name}] LLM response received: {response_text[:200]}...")
                
                # Parse and validate
                parsed_data = self._parse_output(response_text)
                validated_output = self._validate_with_schema(parsed_data)
                
                self._log(f"Successfully validated output", "info")
                logger.info(f"[{self.agent_name}] Successfully validated output")
                return validated_output, self.logs
                
            except Exception as e:
                last_error = str(e)
                self._log(f"Attempt {attempt} failed: {last_error}", "error")
                logger.error(f"[{self.agent_name}] Attempt {attempt} failed: {last_error}")
                logger.error(f"[{self.agent_name}] Traceback: {traceback.format_exc()}")
                
                if attempt < self.max_retries:
                    self._log("Retrying with error context...", "warning")
                    logger.warning(f"[{self.agent_name}] Retrying with error context...")
        
        # All retries exhausted
        self._log(f"All {self.max_retries} attempts failed", "error")
        logger.error(f"[{self.agent_name}] All {self.max_retries} attempts failed")
        raise Exception(f"Agent {self.agent_name} failed after {self.max_retries} attempts: {last_error}")
    
    @abstractmethod
    def _build_prompt(self, input_data: Dict[str, Any]) -> Dict[str, str]:
        """Build prompt for agent. Returns dict with 'system' and 'human' keys."""
        pass
    
    def _build_retry_prompt(self, input_data: Dict[str, Any], error: str, previous_attempt: str) -> Dict[str, str]:
        """Build retry prompt with error context."""
        from agents.prompts import RETRY_PROMPT
        
        base_prompt = self._build_prompt(input_data)
        
        # Validate base_prompt
        if not base_prompt:
            logger.error(f"[{self.agent_name}] _build_prompt returned None in retry")
            raise ValueError(f"[{self.agent_name}] _build_prompt returned None")
        if not isinstance(base_prompt, dict):
            logger.error(f"[{self.agent_name}] _build_prompt returned {type(base_prompt)} in retry")
            raise ValueError(f"[{self.agent_name}] _build_prompt returned {type(base_prompt)}, expected dict")
        if "system" not in base_prompt:
            logger.error(f"[{self.agent_name}] _build_prompt missing 'system' key in retry. Keys: {list(base_prompt.keys())}")
            raise ValueError(f"[{self.agent_name}] _build_prompt missing 'system' key")
        
        retry_context = RETRY_PROMPT.format(
            error_message=error,
            previous_attempt=previous_attempt[:500] if previous_attempt else "No previous attempt"  # Truncate for context
        )
        
        return {
            "system": base_prompt["system"] + "\n\n" + retry_context,
            "human": base_prompt.get("human", "")
        }
    
    def create_step(self, output: Any, status: str = "completed") -> AgentStep:
        """Create an AgentStep from output."""
        return AgentStep(
            agent_name=self.agent_name,
            status=status,
            output=output.model_dump() if hasattr(output, 'model_dump') else output,
            logs=self.logs.copy(),
            timestamp=get_timestamp()
        )
