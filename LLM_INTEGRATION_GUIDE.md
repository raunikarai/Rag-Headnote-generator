# LLM Integration Guide - Gemini API

## Overview

The RAG Headnote Generator has been enhanced with **Google Gemini API** integration to provide AI-powered legal headnote generation. This replaces rule-based analysis with intelligent LLM processing while maintaining deterministic citation extraction.

## Architecture

```
User Document
    ↓
[Ingestion & Chunking] (existing)
    ↓
[Embedding & Retrieval] (existing)
    ↓
[LLM Generation] ← NEW
    ├── Facts extraction
    ├── Issue identification
    ├── Held decision
    ├── IRAC analysis
    └── CREAC analysis
    ↓
[Citation Verification] (existing)
    ↓
[QA Workflow] → Dashboard
```

## Files Created/Modified

### New Files

1. **`generation/llm.py`** (NEW)
   - Core LLM integration module
   - Functions:
     - `generate_headnote(context: str)` - Main LLM generation function
     - `generate_headnote_raw(context: str)` - Raw text generation
     - Internal helpers for prompt building and response parsing

### Modified Files

1. **`generation/headnote_generator.py`**
   - Added imports from `generation.llm`
   - New functions:
     - `build_headnote_with_llm()` - AI-powered generation
     - `build_headnote_hybrid()` - Combined AI + citation extraction
     - `_prepare_context_for_llm()` - Context preparation utility
   - Backward compatible with existing functions

2. **`main.py`**
   - Updated imports to include new LLM functions
   - Modified `/generate` endpoint to use `build_headnote_hybrid()`
   - Added error handling with fallback to rule-based generation

3. **`requirements.txt`**
   - Added `google-generativeai==0.4.1`

## Configuration

### Environment Setup

Add to `.env`:
```
GEMINI_API_KEY=your_api_key_here
```

**Get API Key:**
1. Go to [Google AI Studio](https://aistudio.google.com/apikey)
2. Click "Create API Key"
3. Copy the key to `.env`

### Dependencies

Install with:
```bash
pip install google-generativeai==0.4.1
```

Or use existing setup:
```bash
pip install -r requirements.txt
```

## Core Functions

### 1. `generate_headnote(context: str) -> Dict`

Main function for structured headnote generation.

**Input:**
- `context` (str): Combined retrieved document chunks

**Output:**
```python
{
    "facts": ["Fact 1", "Fact 2", ...],
    "issues": ["Issue 1", "Issue 2", ...],
    "held": "Decision text...",
    "irac": {
        "issue": "...",
        "rule": "...",
        "application": "...",
        "conclusion": "..."
    },
    "creac": {
        "conclusion": "...",
        "rule": "...",
        "explanation": "...",
        "application": "..."
    }
}
```

**Example:**
```python
from generation.llm import generate_headnote

context = "In Smith v. Jones, the court found that..."
result = generate_headnote(context)
print(result["facts"])  # ["...", "..."]
print(result["irac"])   # {"issue": "...", ...}
```

### 2. `build_headnote_hybrid(retrieved_sections, metadata) -> Dict`

Combines LLM generation with deterministic citation extraction.

**Input:**
- `retrieved_sections` (Dict): Retrieved chunks by section
- `metadata` (Dict): Document metadata

**Output:**
- LLM-generated headnote with added citations dictionary

**When to use:** Production - combines AI intelligence with reliable citation extraction

### 3. `build_headnote_with_llm(retrieved_sections) -> Dict`

Pure LLM generation (no citation extraction).

**When to use:** When you only want AI analysis without deterministic citation verification

## Data Flow in /generate Endpoint

```
1. User uploads document
2. Document ingestion & chunking (existing)
3. Embedding generation & retrieval (existing)
4. Retrieved chunks passed to build_headnote_hybrid()
5. build_headnote_hybrid() calls:
   - _prepare_context_for_llm() → cleans chunks
   - build_headnote_with_llm() → calls generate_headnote()
   - generate_headnote() → calls Gemini API
   - Citation extraction → verify_citations()
6. Result stored in QA database
7. Dashboard displays results
```

## Prompt Template

The system uses this legal-focused prompt:

```
You are a legal expert.

Using ONLY the provided context, generate a structured legal headnote.

Context:
{context}

Output format:
- Facts: 3-5 key facts
- Issues: 1-3 legal questions
- Held: Final decision
- IRAC: Issue, Rule, Application, Conclusion
- CREAC: Conclusion, Rule, Explanation, Application, Conclusion

Rules:
- Do NOT copy raw text
- Do NOT hallucinate
- Keep output concise and structured
```

## Error Handling

### API Failures

If Gemini API fails:

```python
# In main.py /generate endpoint:
try:
    llm_headnote = build_headnote_hybrid(retrieved, metadata)
except Exception as e:
    print(f"[LLM Generation] Failed, falling back: {str(e)}")
    # Falls back to rule-based generation
    headnote = build_headnote(retrieved)
```

### Fallback Behavior

- If `GEMINI_API_KEY` not set: Raises `ValueError`
- If API request fails: Returns fallback response with placeholder text
- If context empty: Returns empty response structure

## Model Configuration

Current settings in `generation/llm.py`:
- **Model**: `gemini-1.5-flash` (fast, cost-effective)
- **Temperature**: 0.3 (consistent output)
- **Top-p**: 0.95 (balanced diversity)
- **Top-k**: 40 (focused sampling)
- **Max output tokens**: 2000

**To change model:**
```python
# In llm.py, line ~145
model = genai.GenerativeModel("gemini-1.5-pro")  # Higher quality
```

## Testing

### Test LLM Generation Directly

```python
from generation.llm import generate_headnote

context = """
In Smith v. Jones (2023), the court held that contractual obligations require 
good faith performance. The plaintiff argued the defendant breached the sales 
agreement. The court found insufficient evidence of breach.
"""

result = generate_headnote(context)
print("Facts:", result["facts"])
print("IRAC Issue:", result["irac"]["issue"])
```

### Test Hybrid Generation

```python
from generation.headnote_generator import build_headnote_hybrid

retrieved_sections = {
    "Facts": [{"text": "...", "page": 1}],
    "Issues": [{"text": "...", "page": 1}],
    "Held": [{"text": "...", "page": 2}]
}

metadata = {
    "statutes": ["Section 15 of Contract Act"],
    "precedents": ["Smith v. Jones (2023)"]
}

result = build_headnote_hybrid(retrieved_sections, metadata)
print(result["citations"])
```

## Performance Considerations

### Context Limit
- Maximum 3-5 chunks per section (to stay within token limits)
- Automatic truncation in `_prepare_context_for_llm()`

### Response Time
- `gemini-1.5-flash`: ~2-5 seconds per document
- Total pipeline: ~10-15 seconds (including retrieval)

### Cost
- ~0.075/1M input tokens
- ~0.3/1M output tokens
- Typical document: ~$0.01-0.05

## Logging

The system logs all LLM operations:

```
[LLM] Successfully generated headnote (context length: 3245 chars)
[Headnote] Generated hybrid headnote with LLM + citation extraction
[LLM] Error during API call: (details...)
```

Check logs with:
```bash
# Terminal where backend is running will show logs
# Or check application logs if deployed
```

## Troubleshooting

### Issue: "GEMINI_API_KEY environment variable not set"

**Solution:**
```bash
export GEMINI_API_KEY=your_key_here
# Or add to .env file
```

### Issue: "ModuleNotFoundError: No module named 'google'"

**Solution:**
```bash
pip install google-generativeai==0.4.1
```

### Issue: API Rate Limiting

**Solution:**
- Free tier: 60 requests/minute
- Upgrade API key for higher limits
- Add retry logic with exponential backoff (future improvement)

### Issue: Empty Headnotes Returned

**Possible causes:**
- Context too short or irrelevant
- API quota exceeded
- Network connectivity issue

**Solution:**
- Check logs for error messages
- Verify retrieved context quality
- Test with longer documents first

## Future Enhancements

1. **Streaming Responses**: Use streaming API for real-time generation
2. **Fine-tuning**: Train model on custom legal cases
3. **Multi-language**: Extend to other languages
4. **Batch Processing**: Process multiple documents simultaneously
5. **Caching**: Cache similar contexts to reduce API calls
6. **Custom Prompts**: Allow template customization per user

## API Reference

### generate_headnote(context: str) → Dict

```python
@param context: Combined text from retrieved chunks
@return: Dictionary with facts, issues, held, irac, creac
@throws: ValueError if GEMINI_API_KEY not set
```

### generate_headnote_raw(context: str) → str

```python
@param context: Combined text from retrieved chunks
@return: Raw text response from Gemini
```

### build_headnote_with_llm(retrieved_sections: Dict) → Dict

```python
@param retrieved_sections: {"Facts": [...], "Issues": [...], "Held": [...]}
@return: LLM-generated structured headnote
```

### build_headnote_hybrid(retrieved_sections: Dict, metadata: Dict) → Dict

```python
@param retrieved_sections: Retrieved chunks organized by section
@param metadata: Document metadata including statutes/precedents
@return: Hybrid output with LLM + deterministic citations
```

## Support

For issues or questions:
1. Check logs for error messages
2. Verify GEMINI_API_KEY is set correctly
3. Test with simpler documents first
4. Review Gemini API documentation: https://ai.google.dev/docs

---

**Last Updated**: March 24, 2026
**Version**: 1.0
**Status**: Production Ready ✓
