"""
OmniResolve v2 — AI Prompts for llama3.2 JSON mode
All prompts request strict JSON with well-defined schemas.
"""

NLP_ANALYSIS_SYSTEM = """\
You are an expert banking complaint analyst. 
Always respond with valid JSON only — no markdown, no prose, just the JSON object.
Analyse the customer complaint and extract all required fields."""

NLP_ANALYSIS_PROMPT = """\
Analyse this banking customer complaint and return a JSON object with EXACTLY these fields:

{{
  "category": "<Account|Cards|Loans|Digital_Banking|Fraud|Customer_Service|Other>",
  "subcategory": "<specific issue within category>",
  "sentiment": "<positive|neutral|negative>",
  "sentiment_score": <float -1.0 to 1.0>,
  "priority": "<critical|high|medium|low>",
  "urgency_score": <float 0.0 to 1.0>,
  "entities": {{
    "amount": "<monetary amount mentioned or null>",
    "product": "<specific banking product mentioned or null>",
    "date": "<date mentioned or null>",
    "transaction_id": "<transaction ID mentioned or null>"
  }},
  "summary": "<1-2 sentence plain-language summary>",
  "draft_response": "<professional, empathetic draft response to send to the customer, 3-5 sentences>"
}}

Customer complaint:
{complaint_text}

Customer channel: {channel}
Customer history summary: {history_summary}
"""

CONVERSATION_SUMMARY_PROMPT = """\
Summarise this customer complaint conversation in 1-2 sentences for an agent who is about to handle it.
Be factual and highlight the key issue and any prior resolution attempts.

Conversation:
{conversation}

Return JSON: {{"summary": "<summary text>"}}
"""

ROOT_CAUSE_PROMPT = """\
Analyse these {count} related banking complaints about '{category}' and identify the root cause.

Complaints:
{complaints_json}

Return JSON:
{{
  "root_cause": "<description of the systemic root cause>",
  "affected_area": "<system, process, or policy causing this>",
  "recommendation": "<recommended fix>",
  "severity": "<critical|high|medium|low>",
  "confidence": <float 0.0 to 1.0>
}}
"""

DRAFT_RESPONSE_PROMPT = """\
Write a professional, empathetic response to this banking complaint.

Customer name: {customer_name}
Complaint category: {category}
Complaint: {complaint_text}
Conversation history: {history}
Resolution actions taken: {actions}

Rules:
- Start with acknowledging the issue
- Be empathetic but professional
- Do NOT make promises about timelines unless certain
- Do NOT include interest rate claims without disclaimer
- End with next steps

Return JSON: {{"response": "<full response text>"}}
"""

COMPLIANCE_CHECK_PROMPT = """\
Check this outbound banking message for regulatory compliance issues.

Message:
{message}

Check for:
1. Prohibited terms (guarantees, assured returns, risk-free)
2. Loan/credit offers without required disclaimers
3. Interest rate claims without regulatory disclaimers
4. Personal data exposure
5. Misleading statements

Return JSON:
{{
  "compliant": <true|false>,
  "confidence": <float 0.0 to 1.0>,
  "flags": ["<list of specific issues found>"],
  "reason": "<brief explanation>"
}}
"""

NEXT_BEST_ACTIONS_PROMPT = """\
Based on this complaint analysis, recommend the top 3 next-best actions for the agent.

Category: {category}
Priority: {priority}
Sentiment: {sentiment}
Entities: {entities}
Summary: {summary}

Return JSON:
{{
  "actions": [
    {{"action": "<action text>", "reason": "<why this action>", "urgency": "<immediate|within_hour|within_day>"}},
    {{"action": "<action text>", "reason": "<why this action>", "urgency": "<immediate|within_hour|within_day>"}},
    {{"action": "<action text>", "reason": "<why this action>", "urgency": "<immediate|within_hour|within_day>"}}
  ]
}}
"""
