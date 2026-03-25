"""
LLM Integration Module - Gemini API for Legal Headnote Generation

This module handles all interactions with Google's Gemini API for generating
structured legal headnotes from retrieved context.
"""

import os
import json
import re
from typing import Dict, Union, Optional
import google.generativeai as genai


def _initialize_gemini():
    """Initialize Gemini API with API key from environment."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable not set")
    genai.configure(api_key=api_key)


def _build_legal_headnote_prompt(context: str) -> str:
    """Build the structured prompt for legal headnote generation."""
    return f"""You are a legal expert with expertise in legal analysis and headnote writing.

Using ONLY the provided context, generate a structured legal headnote with careful analysis.

Context:
{context}

Generate the following structure (be concise and clear):

Facts:
- Summarize the key facts in 3-5 concise bullet points
- Only include facts directly supported by the context

Issues:
- Frame 1-3 legal issues as clear questions
- Each issue should be distinct and answerable from the context

Held:
- Provide the final decision and reasoning
- State what was decided and why

IRAC:
- Issue: The legal question being addressed
- Rule: The applicable law or legal principle
- Application: How the rule applies to these facts
- Conclusion: The outcome based on the application

CREAC:
- Conclusion: State the outcome upfront
- Rule: Explain the applicable law
- Explanation: Elaborate with relevant examples or principles
- Application: Apply the rule to these specific facts
- Conclusion: Restate the conclusion for emphasis

Important Rules:
- Do NOT copy raw text from the context
- Do NOT hallucinate information not present in the context
- Keep all sections concise and well-structured
- Use bullet points where appropriate
- Maintain legal accuracy and precision"""


def _parse_llm_response(response_text: str) -> Dict[str, Union[str, Dict, list]]:
    """
    Parse the LLM response into a structured dictionary.
    Handles both markdown (**Facts:**) and plain (Facts:) formats.
    
    Args:
        response_text: Raw response from Gemini API
        
    Returns:
        Dictionary with keys: facts, issues, held, irac, creac
    """
    try:
        result = {
            "facts": [],
            "issues": [],
            "held": "",
            "irac": {},
            "creac": {}
        }
        
        # Replace markdown bold markers for cleaner parsing
        text = response_text.replace("**", "")
        
        # Split into lines for sequential parsing
        lines = text.split('\n')
        current_section = None
        section_content = []
        
        for line in lines:
            line_stripped = line.strip()
            
            # Check for section headers (case-insensitive, with or without colon)
            if line_stripped and ':' in line_stripped:
                line_lower = line_stripped.lower()
                
                # Try to identify section header
                section_name = None
                if line_lower.startswith('facts:'):
                    section_name = 'facts'
                elif line_lower.startswith('issues:'):
                    section_name = 'issues'
                elif line_lower.startswith('held:'):
                    section_name = 'held'
                elif line_lower.startswith('irac:'):
                    section_name = 'irac'
                elif line_lower.startswith('creac:'):
                    section_name = 'creac'
                
                # If we found a new section, save the current one
                if section_name:
                    if current_section and section_content:
                        result = _store_section(result, current_section, section_content)
                    
                    current_section = section_name
                    # Extract content after the colon if present
                    content_after_colon = line_stripped.split(':', 1)[1].strip()
                    section_content = [content_after_colon] if content_after_colon else []
                    continue
            
            # Add line to current section content
            if current_section and line_stripped:
                section_content.append(line_stripped)
        
        # Save the last section
        if current_section and section_content:
            result = _store_section(result, current_section, section_content)
        
        return result
    except Exception as e:
        print(f"Error parsing LLM response: {str(e)}")
        import traceback
        traceback.print_exc()
        return _get_fallback_response()


def _store_section(result: Dict, section: str, content: list) -> Dict:
    """Store parsed section content into result dictionary."""
    combined = '\n'.join(content).strip()
    
    if section == 'facts':
        # Extract bullet points (remove *, -, •, etc.)
        lines = combined.split('\n')
        facts = []
        for line in lines:
            line = line.strip()
            # Remove bullet markers
            line = re.sub(r'^[\*\-•\s]+', '', line).strip()
            if line and len(line) > 5 and line not in ['Summarize the key facts', 'Only include facts']:
                facts.append(line)
        result['facts'] = facts
        
    elif section == 'issues':
        lines = combined.split('\n')
        issues = []
        for line in lines:
            line = line.strip()
            line = re.sub(r'^[\*\-•\s]+', '', line).strip()
            if line and len(line) > 5 and line not in ['Frame 1-3 legal issues']:
                issues.append(line)
        result['issues'] = issues
        
    elif section == 'held':
        # Remove bullet points for held, keep as continuous text
        lines = combined.split('\n')
        held_text = []
        for line in lines:
            line = line.strip()
            line = re.sub(r'^[\*\-•\s]+', '', line).strip()
            if line and len(line) > 2:
                held_text.append(line)
        result['held'] = ' '.join(held_text)
        
    elif section == 'irac':
        result['irac'] = _parse_nested_sections(combined)
        
    elif section == 'creac':
        result['creac'] = _parse_nested_sections(combined)
    
    return result


def _parse_nested_sections(text: str) -> Dict[str, str]:
    """Parse nested sections like IRAC and CREAC with sub-keys."""
    subsections = {}
    lines = text.split('\n')
    current_key = None
    current_value = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Check if line contains a key (Issue:, Rule:, Application:, etc.)
        # Handle both "Issue:" and "**Issue:**" formats
        line_clean = line.replace('*', '')
        
        if ':' in line_clean and not line_clean.startswith('-') and not line_clean.startswith('*'):
            # Extract key before colon
            match = re.match(r'^([A-Za-z\s]+?):\s*(.*)', line_clean)
            if match:
                # Save previous key-value
                if current_key and current_value:
                    subsections[current_key] = ' '.join(current_value).strip()
                
                current_key = match.group(1).strip().lower()
                current_value = [match.group(2).strip()] if match.group(2).strip() else []
            else:
                # Just a bullet point content
                line = re.sub(r'^[\*\-•\s]+', '', line).strip()
                if current_key and line:
                    current_value.append(line)
        else:
            # Content line (bullet point)
            line = re.sub(r'^[\*\-•\s]+', '', line).strip()
            if current_key and line:
                current_value.append(line)
    
    # Add final key-value
    if current_key and current_value:
        subsections[current_key] = ' '.join(current_value).strip()
    
    return subsections


def _get_fallback_response() -> Dict:
    """Return a fallback response when LLM generation fails."""
    return {
        "facts": ["Unable to generate facts - context may be insufficient"],
        "issues": ["Unable to identify issues - context may be insufficient"],
        "held": "Unable to generate holding - LLM service temporarily unavailable",
        "irac": {
            "issue": "Unable to process",
            "rule": "Unable to process",
            "application": "Unable to process",
            "conclusion": "Unable to process"
        },
        "creac": {
            "conclusion": "Unable to process",
            "rule": "Unable to process",
            "explanation": "Unable to process",
            "application": "Unable to process"
        },
        "error": "LLM generation failed - fallback response used"
    }


def generate_headnote(context: str, use_json_mode: bool = True) -> Dict[str, Union[str, Dict, list]]:
    """
    Generate a structured legal headnote using Gemini API.
    
    Args:
        context: Combined retrieved context chunks from the document
        use_json_mode: Whether to optimize for structured output (default: True)
        
    Returns:
        Dictionary with keys: facts, issues, held, irac, creac
        
    Raises:
        ValueError: If GEMINI_API_KEY is not set
        Exception: Other errors are caught and fallback is returned
    """
    try:
        # Initialize Gemini
        _initialize_gemini()
        
        # Build prompt
        prompt = _build_legal_headnote_prompt(context)
        
        # Call Gemini API
        # Use gemini-2.5-flash (latest available)
        # Fallback chain: 2.5-flash → 2.0-flash → Latest
        try:
            model = genai.GenerativeModel("gemini-2.5-flash")
        except Exception:
            try:
                model = genai.GenerativeModel("gemini-2.0-flash")
            except Exception:
                model = genai.GenerativeModel("gemini-flash-latest")
        
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": 0.3,  # Lower temperature for consistency
                "top_p": 0.95,
                "top_k": 40,
                "max_output_tokens": 2000,
            }
        )
        
        # Extract and parse response
        response_text = response.text
        parsed_response = _parse_llm_response(response_text)
        
        print(f"[LLM] Successfully generated headnote (context length: {len(context)} chars)")
        return parsed_response
        
    except ValueError as ve:
        print(f"[LLM] Configuration error: {str(ve)}")
        raise
    except Exception as e:
        print(f"[LLM] Error during API call: {str(e)}")
        # Return fallback if API fails
        return _get_fallback_response()


def generate_headnote_raw(context: str) -> str:
    """
    Generate a raw text headnote (unstructured) using Gemini API.
    Useful for fallback or simpler use cases.
    
    Args:
        context: Combined retrieved context chunks
        
    Returns:
        Raw text response from Gemini
    """
    try:
        _initialize_gemini()
        prompt = _build_legal_headnote_prompt(context)
        # Use same model selection as main function
        try:
            model = genai.GenerativeModel("gemini-2.5-flash")
        except Exception:
            try:
                model = genai.GenerativeModel("gemini-2.0-flash")
            except Exception:
                model = genai.GenerativeModel("gemini-flash-latest")
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        print(f"[LLM] Error generating raw headnote: {str(e)}")
        return "Unable to generate headnote - please try again"
