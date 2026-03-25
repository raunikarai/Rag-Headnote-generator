#!/usr/bin/env python3
"""
Quick test script to verify LLM integration fixes.
Tests model fallback and type handling.
"""

import os
import sys

# Add project root to path
sys.path.insert(0, '/home/raunika08/RAG Headnote Generator')

from generation.llm import generate_headnote
from generation.headnote_generator import build_headnote_hybrid

def test_llm_response_type():
    """Test that LLM always returns a dict."""
    print("\n[TEST 1] Testing LLM response type handling...")
    
    context = """
    In Smith v. Jones (2023), the defendant allegedly breached a contract
    by failing to deliver goods within the agreed timeframe. The plaintiff
    filed suit seeking damages. The court examined the contract terms and
    found that the delivery date was subject to force majeure provisions.
    The court held that the defendant was not liable due to events beyond
    its control. Therefore, judgment was entered in favor of the defendant.
    """
    
    try:
        result = generate_headnote(context)
        
        # Check that result is dict
        assert isinstance(result, dict), f"Expected dict, got {type(result)}"
        print("✓ Response is a dict")
        
        # Check required keys
        required_keys = ["facts", "issues", "held", "irac", "creac"]
        for key in required_keys:
            assert key in result, f"Missing key: {key}"
        print(f"✓ All required keys present: {required_keys}")
        
        # Check nested structures
        assert isinstance(result["facts"], list), f"facts should be list, got {type(result['facts'])}"
        print("✓ facts is a list")
        
        assert isinstance(result["issues"], list), f"issues should be list, got {type(result['issues'])}"
        print("✓ issues is a list")
        
        assert isinstance(result["irac"], dict), f"irac should be dict, got {type(result['irac'])}"
        print("✓ irac is a dict")
        
        assert isinstance(result["creac"], dict), f"creac should be dict, got {type(result['creac'])}"
        print("✓ creac is a dict")
        
        print("\n✅ LLM Response Type Test PASSED")
        return True
        
    except Exception as e:
        print(f"\n❌ LLM Response Type Test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_hybrid_generation():
    """Test hybrid generation with retrieved sections."""
    print("\n[TEST 2] Testing hybrid generation...")
    
    retrieved_sections = {
        "Facts": [
            {"text": "The plaintiff contracted with defendant to build a house", "page": 1, "section": "Facts"},
            {"text": "Defendant failed to complete the work within 6 months", "page": 2, "section": "Facts"}
        ],
        "Issues": [
            {"text": "Whether defendant breached the contract", "page": 3, "section": "Issues"}
        ],
        "Held": [
            {"text": "Court found breach and awarded damages", "page": 4, "section": "Held"}
        ]
    }
    
    metadata = {
        "statutes": ["Section 15 of Contract Act", "Section 73 of Contract Act"],
        "precedents": ["Smith v. Jones (2023)", "Brown v. Green (2022)"],
        "keywords": ["breach", "contract", "damages"]
    }
    
    try:
        result = build_headnote_hybrid(retrieved_sections, metadata)
        
        assert isinstance(result, dict), f"Expected dict, got {type(result)}"
        print("✓ Hybrid result is a dict")
        
        # Check for citations
        assert "citations" in result, "Missing citations in hybrid result"
        print("✓ Citations field present")
        
        assert "statutes" in result["citations"], "Missing statutes in citations"
        assert "precedents" in result["citations"], "Missing precedents in citations"
        print("✓ Citation structure correct")
        
        print("\n✅ Hybrid Generation Test PASSED")
        return True
        
    except Exception as e:
        print(f"\n❌ Hybrid Generation Test FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("LLM Integration Fix Verification")
    print("=" * 60)
    
    test1 = test_llm_response_type()
    test2 = test_hybrid_generation()
    
    print("\n" + "=" * 60)
    if test1 and test2:
        print("✅ ALL TESTS PASSED")
        print("=" * 60)
        sys.exit(0)
    else:
        print("❌ SOME TESTS FAILED")
        print("=" * 60)
        sys.exit(1)
