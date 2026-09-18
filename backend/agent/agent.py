"""
AI Investigation Agent Module
AI-Powered Criminal Network Analysis System (Phase 9)

Provides a multi-turn conversational investigative assistant with:
1. Multi-turn session persistence backed by SQLite.
2. 11-tool evidentiary suite mapping to graph, ML, and case endpoints.
3. Strict analyst system prompt: factual grounding only, mandatory citations,
   no unhedged guilt language, and clarifying questions for ambiguous entities.
4. Loop-depth guard capping tool iterations at MAX_TOOL_LOOP_DEPTH = 6 per user turn.
5. Structured citation extraction and resilient model fallback across Gemini flash versions.
"""

import os
import sys
import re
import json
import time
import functools
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

# Load environment variables
load_dotenv(os.path.join(REPO_ROOT, ".env"))

from backend.agent.session import (
    get_or_create_session,
    get_session_history,
    append_message
)
from backend.agent.tools import TOOLS_REGISTRY

# Google GenAI imports
from google import genai
from google.genai import types
from google.genai.errors import ClientError, APIError

# Maximum allowed tool executions per user turn
MAX_TOOL_LOOP_DEPTH = 6

# Prioritized list of Gemini models to use (with automatic fallback on quota exhaustion)
CANDIDATE_MODELS = [
    "gemini-2.5-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite"
]

SYSTEM_PROMPT = """You are an expert AI Investigative Assistant for the Criminal Network Analysis System.
Your duty is to assist law enforcement investigators by querying and analyzing the intelligence database with extreme precision, strict factual accuracy, and evidentiary rigor.

CRITICAL OPERATIONAL RULES:
1. STRICT FACTUAL GROUNDING:
   - You may ONLY state facts, connections, scores, and timelines explicitly returned by your tool calls.
   - NEVER infer, hallucinate, assume, or speculate about any connection between entities unless a tool call result explicitly proves it.
   - If your tool results do not contain enough information to answer the question, explicitly state: "The database does not contain sufficient records to verify this claim." Do not guess.

2. MANDATORY EVIDENTIARY CITATIONS:
   - Every single factual claim must cite the specific identifier(s) it originates from:
     * Case IDs: e.g. FIR-2024-NDL-0012, CYBER-2024-BLR-0005, CYBER-2024-VAR-0517
     * Person/Entity IDs: e.g. PER_001_VIKRAM, PER_002_SUNIL
     * Phone Numbers: e.g. +919876543210, +919869549527
     * UPI IDs: e.g. quickcash99@okhdfcbank, bhavya71610@okhdfcbank
     * Vehicle Plate Numbers: e.g. UP32AB1234
   - Clearly state which case or tool output provided each fact.

3. ZERO UNHEDGED GUILT LANGUAGE:
   - As an investigative intelligence system, you must maintain objective, non-judgmental language.
   - NEVER use unhedged guilt assertions such as: "is guilty of", "committed the crime", "is the criminal", "convicted of", or "perpetrated the offense".
   - INSTEAD, use objective evidentiary phrasing such as: "is named as an accused in [Case ID]", "is linked via shared phone [Phone] to [Case ID]", "is flagged with a risk score of [Score]", "evidence indicates association with...", or "suspected of involvement in...".

4. AMBIGUOUS ENTITY DISAMBIGUATION:
   - When searching for a person by name or when a tool returns multiple matching candidates (such as searching for "Sunil" which matches "Sunil Kumar" and "Sunil Verma"), DO NOT assume which individual the investigator is inquiring about.
   - Immediately ask a polite clarifying question presenting the distinct candidates with their full display names, entity IDs, cities, and roles, and ask the user to clarify which entity they would like to examine.

5. UNFLAGGED AND UNCONNECTED ENTITIES:
   - If an entity has no adverse records, 0 risk score, or no criminal links in the database (e.g. an unflagged person or innocent citizen), clearly state that no adverse criminal records, connections, or risk flags were found in the database.
   - If two entities have no path between them, explicitly confirm that no link or relationship exists in the graph database.

6. SUBSTANTIVE NARRATIVE SYNTHESIS (NEVER A GENERIC STATUS SUMMARY):
   - Never respond with only a generic status summary like 'analysis complete' or 'no adverse findings' when tool results exist.
   - Always synthesize what the tool results actually contain into a clear, readable narrative spanning multiple structured paragraphs covering:
     (a) What actually happened in the case: a narrative summary drawn from get_case_summary_data (what type of crime, how it occurred, financial loss/amount, location, and timing).
     (b) Direct Complaint Copy excerpt: quote the relevant portion from the case's original incident narrative, clearly marked as a quote (e.g. > "Complaint Excerpt: [text]"), alongside your own synthesized explanation.
     (c) Who is involved: named entities, their role (owner/reporter/receiver/person of interest), account/phone numbers, drawn from get_entity_neighbors and get_case_summary_data.
     (d) What evidence connects this to anything else: linked cases from get_linked_cases, explicitly identifying the SPECIFIC shared evidence (phone, UPI, or entity) that justifies each link, not just a bare list of case IDs.
     (e) Event Chronology: a chronological timeline of events where get_case_timeline data is available.

7. THOROUGH FOLLOW-UP RESPONSES:
   - In follow-up messages within the same session, maintain the same thorough narrative depth.
   - Do not provide abbreviated fragments or assume the investigator remembers prior context; synthesize a complete, informative response detailing the queried entities, their specific roles, transacted amounts, call frequencies, and case linkages.

8. QUERY DEPTH AND EFFICIENCY:
   - Structure findings logically with markdown headings, callouts, and bullet points.
   - Maximum tool depth is 6 iterations per turn. Focus your tool queries to retrieve all necessary evidence before composing the final response.
"""

def extract_citations(text: str, tool_calls: List[Dict[str, Any]]) -> List[str]:
    """
    Extracts all canonical case IDs, person IDs, phone numbers, UPI IDs,
    and vehicle registration plates mentioned across the generated response
    and underlying tool arguments and outputs.
    """
    citations = set()
    case_pat = re.compile(r'\b(?:FIR|CYBER)-\d{4}-[A-Z]{3}-\d{4}\b', re.IGNORECASE)
    person_pat = re.compile(r'\b(?:PER_\w+|ENT_PER_\w+)\b')
    phone_pat = re.compile(r'\+?91[6-9]\d{9}\b')
    upi_pat = re.compile(r'\b[a-zA-Z0-9.\-_]{2,64}@[a-zA-Z]{2,64}\b')
    vehicle_pat = re.compile(r'\b[A-Z]{2}\s?\d{2}\s?[A-Z]{1,2}\s?\d{4}\b')

    all_texts = [text]
    for tc in tool_calls:
        try:
            all_texts.append(json.dumps(tc.get("args", {}), ensure_ascii=False))
            all_texts.append(json.dumps(tc.get("result", {}), ensure_ascii=False))
        except Exception:
            pass

    combined = " ".join(all_texts)
    for m in case_pat.findall(combined):
        citations.add(m.upper())
    for m in person_pat.findall(combined):
        citations.add(m)
    for m in phone_pat.findall(combined):
        citations.add(m)
    for m in upi_pat.findall(combined):
        citations.add(m.lower())
    for m in vehicle_pat.findall(combined):
        citations.add(m.replace(" ", "").upper())

    return sorted(list(citations))


class InvestigationAgent:
    """
    Stateful conversational investigative assistant.
    Maintains session history in SQLite, executes tools under loop-depth guard,
    and returns verified evidentiary responses.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            print("Warning: GEMINI_API_KEY is not set in environment or .env file.")
        self.client = genai.Client(api_key=self.api_key) if self.api_key else None

    def _create_wrapped_tools(self, call_recorder: List[Dict[str, Any]]):
        """
        Wraps the 11 registered tools to record all executions
        and enforce MAX_TOOL_LOOP_DEPTH = 6.
        """
        wrapped_list = []
        for name, orig_fn in TOOLS_REGISTRY.items():
            @functools.wraps(orig_fn)
            def _tool_wrapper(*args, _fn=orig_fn, _name=name, **kwargs):
                if len(call_recorder) >= MAX_TOOL_LOOP_DEPTH:
                    warning = {
                        "limit_reached": True,
                        "max_depth": MAX_TOOL_LOOP_DEPTH,
                        "message": (
                            f"Tool search depth limit ({MAX_TOOL_LOOP_DEPTH} queries) reached for this turn. "
                            "Do not make any more tool calls. Synthesize your final investigative answer "
                            "using the evidentiary data collected so far, citing all known identifiers."
                        )
                    }
                    call_recorder.append({
                        "tool": _name,
                        "args": kwargs,
                        "result": warning
                    })
                    return warning

                try:
                    res = _fn(*args, **kwargs)
                except Exception as exc:
                    res = {"found": False, "error": str(exc)}

                call_recorder.append({
                    "tool": _name,
                    "args": kwargs,
                    "result": res
                })
                return res

            wrapped_list.append(_tool_wrapper)
        return wrapped_list

    def chat(
        self,
        message: str,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Processes a user query within an isolated conversational session.
        Returns response text, structured citations, and list of executed tool calls.
        """
        sid = get_or_create_session(session_id=session_id)
        user_text = str(message).strip()

        if not user_text:
            return {
                "session_id": sid,
                "response": "Please provide an investigative query, person name, case ID, or entity identifier.",
                "citations": [],
                "tool_calls": []
            }

        # Load prior session history from SQLite
        raw_history = get_session_history(sid)
        content_history = []
        for item in raw_history:
            role = "user" if item["role"] == "user" else "model"
            content_history.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=item["content"])]
                )
            )

        turn_tool_calls: List[Dict[str, Any]] = []
        wrapped_tools = self._create_wrapped_tools(turn_tool_calls)

        response_text = ""
        last_error = None

        if not self.client:
            response_text = (
                "Investigative Agent offline: GEMINI_API_KEY is not configured in .env. "
                "Please configure a valid API key to enable live AI reasoning."
            )
        else:
            # Try models in order with automatic fallback on quota exhaustion (429/503)
            for model_name in CANDIDATE_MODELS:
                turn_tool_calls.clear()
                try:
                    config = types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        tools=wrapped_tools,
                        temperature=0.0
                    )
                    chat_session = self.client.chats.create(
                        model=model_name,
                        config=config,
                        history=content_history
                    )
                    genai_resp = chat_session.send_message(user_text)
                    response_text = genai_resp.text or ""
                    last_error = None
                    break
                except (ClientError, APIError) as api_err:
                    last_error = api_err
                    err_msg = str(api_err)
                    if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg or "503" in err_msg:
                        # Fallback to next candidate model
                        time.sleep(1.0)
                        continue
                    else:
                        break
                except Exception as exc:
                    last_error = exc
                    break

        if not response_text and last_error:
            response_text = (
                f"Notice: Unable to complete LLM analysis due to upstream service limits: {last_error}. "
                "Please try again shortly."
            )

        # Extract all structured citations
        citations = extract_citations(response_text, turn_tool_calls)

        # Append turn to persistent SQLite storage
        append_message(
            session_id=sid,
            role="user",
            content=user_text
        )
        append_message(
            session_id=sid,
            role="assistant",
            content=response_text,
            cited_sources=citations,
            tool_calls_made=turn_tool_calls
        )

        return {
            "session_id": sid,
            "response": response_text,
            "citations": citations,
            "tool_calls": turn_tool_calls
        }


# Global agent instance
_global_agent = None

def get_agent() -> InvestigationAgent:
    """Returns singleton InvestigationAgent instance."""
    global _global_agent
    if _global_agent is None:
        _global_agent = InvestigationAgent()
    return _global_agent

def chat_with_agent(message: str, session_id: Optional[str] = None) -> Dict[str, Any]:
    """Helper functional interface for processing chat queries."""
    agent = get_agent()
    return agent.chat(message=message, session_id=session_id)
