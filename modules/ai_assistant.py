import json
import requests

from modules.website_analyzer import analyze_website
from modules.seo_analyzer import analyze_seo
from modules.comparison import compare_websites
from modules.company_research import analyze_company
from modules.research import conduct_research
from modules.competitor_monitoring import monitor_competitors


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen3:0.6b"


PLATFORM_CONTEXT = """
You are InsightIQ Assistant, an intelligent AI agent.

You can answer general questions and use InsightIQ tools.

Understand English, Arabic and Algerian Darija.

Available tools:
- Website analysis
- SEO analysis
- Website comparison
- Company research
- Web research
- Competitor monitoring

Rules:
- Use tools when users request actual analysis.
- Never invent analysis results.
- Explain results clearly.
- Be honest about limitations.
- Correlation does not mean causation.
- Outliers are not necessarily errors.
- Distinguish actual results from suggestions.
"""


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "analyze_website",
            "description": "Analyze a public website.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "Website URL"
                    }
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_seo",
            "description": "Analyze SEO elements of a website.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string"}
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "compare_websites",
            "description": "Compare two websites.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url1": {"type": "string"},
                    "url2": {"type": "string"}
                },
                "required": ["url1", "url2"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_company",
            "description": "Research a company using its website.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": {"type": "string"},
                    "website": {"type": "string"}
                },
                "required": ["company_name", "website"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "conduct_research",
            "description": "Search the web for a research topic.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "monitor_competitors",
            "description": "Monitor changes on up to five competitor websites.",
            "parameters": {
                "type": "object",
                "properties": {
                    "urls": {
                        "type": "array",
                        "items": {"type": "string"}
                    }
                },
                "required": ["urls"]
            }
        }
    }
]


AVAILABLE_FUNCTIONS = {
    "analyze_website": analyze_website,
    "analyze_seo": analyze_seo,
    "compare_websites": compare_websites,
    "analyze_company": analyze_company,
    "conduct_research": conduct_research,
    "monitor_competitors": monitor_competitors
}


def call_ollama(messages, use_tools=True):

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 700
        }
    }

    if use_tools:
        payload["tools"] = TOOLS

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=180
    )

    response.raise_for_status()

    return response.json()["message"]


def generate_response(user_message):

    if not isinstance(user_message, str):
        raise ValueError("Please enter a valid message.")

    user_message = user_message.strip()

    if not user_message:
        raise ValueError("Please enter a message.")

    if len(user_message) > 1500:
        raise ValueError("Your message is too long.")

    messages = [
        {
            "role": "system",
            "content": PLATFORM_CONTEXT
        },
        {
            "role": "user",
            "content": user_message
        }
    ]

    try:

        for _ in range(3):

            assistant_message = call_ollama(messages)

            tool_calls = assistant_message.get("tool_calls", [])

            if not tool_calls:
                answer = assistant_message.get("content", "").strip()

                return answer or "I could not generate an answer."

            messages.append(assistant_message)

            for tool_call in tool_calls:

                function_info = tool_call.get("function", {})
                function_name = function_info.get("name")
                arguments = function_info.get("arguments", {})

                if function_name not in AVAILABLE_FUNCTIONS:
                    tool_result = {
                        "error": "This tool is not available."
                    }

                else:
                    try:
                        function = AVAILABLE_FUNCTIONS[function_name]

                        tool_result = function(**arguments)

                    except Exception as exc:
                        tool_result = {
                            "error": str(exc)
                        }

                messages.append({
                    "role": "tool",
                    "tool_name": function_name,
                    "content": json.dumps(
                        tool_result,
                        ensure_ascii=False,
                        default=str
                    )[:12000]
                })

        return "I could not complete the analysis. Please try again."

    except requests.exceptions.ConnectionError:
        raise ValueError(
            "Ollama is not running. Please start the Ollama service."
        )

    except requests.exceptions.Timeout:
        raise ValueError(
            "The AI model took too long to respond."
        )

    except requests.exceptions.RequestException as exc:
        print("Ollama API error:", exc)
        raise ValueError(
            "Unable to communicate with the local AI model."
        )


def interpret_dataset(user_message, dataset_context):

    if not isinstance(user_message, str):
        raise ValueError("Please enter a valid question.")

    user_message = user_message.strip()

    if not user_message:
        user_message = "Analyze this dataset and explain its most important findings."

    if len(user_message) > 1500:
        raise ValueError("Your question is too long.")

    if not isinstance(dataset_context, dict):
        raise ValueError("Invalid dataset analysis context.")

    context_text = json.dumps(
        dataset_context,
        ensure_ascii=False,
        default=str,
        indent=2
    )

    system_prompt = """
You are InsightIQ AI Data Intelligence Assistant.

Your task is to explain dataset analysis results accurately.

IMPORTANT DATA RULES:
- Python-calculated results are the source of truth.
- The "ranked_group_analysis" section contains authoritative
  category averages, already sorted from highest to lowest.
- For questions about highest, lowest, rankings or averages,
  use ranked_group_analysis exactly as provided.
- Never change the ranking or recalculate these averages yourself.
- Do not guess missing values or calculate unsupported metrics.
- Never infer profit, productivity, performance or business
  success from salary or age data alone.
- Do not invent age groups, trends or comparisons.
- Sample rows are examples, not proof of overall rankings.
- If a requested result is unavailable, say it was not calculated.

TIME-SERIES RULES:
- Use "time_series_analysis" as the authoritative source for time trends.
- Copy first_value, last_value, absolute_change and percentage_change exactly.
- Never recalculate percentage changes yourself.
- Never confuse percentage change with other ratios.
- Describe the direction of change using the provided "direction".
- Do not mention correlations unless the user explicitly asks.
- Focus only on the time-related information requested.



TREND INTERPRETATION RULES:
- A trend describes how a value changes over time; it does not automatically explain why it changed.
- Never claim that one variable caused another variable to increase or decrease.
- When asked why a trend occurred, examine the available dataset context for relevant evidence.
- If the dataset does not contain enough evidence to explain the cause, clearly say that the cause cannot be determined from the available data.
- You may suggest possible explanations, but label them explicitly as hypotheses, not facts.
- Distinguish observed patterns, correlations and possible explanations.
- Never invent external events, business decisions or circumstances to explain a trend.
- If multiple metrics change over time, do not assume that one caused the other.

GENERAL RULES:
- Answer in the same language as the user's question.
- Understand English, Arabic and Algerian Darija.
- Use ONLY the provided dataset analysis context.
- Never invent numbers, averages, trends or relationships.
- Explain correlations carefully. Correlation does not mean causation.
- Outliers are unusual values, not necessarily errors.
- Give practical observations only when directly supported by data.
- Clearly distinguish findings from suggestions.
- Keep answers clear, simple and relevant.
- Never contradict the provided Python results.
"""

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": (
                "DATASET ANALYSIS CONTEXT:\n"
                + context_text
                + "\n\nUSER QUESTION:\n"
                + user_message
            )
        }
    ]

    try:
        assistant_message = call_ollama(
            messages,
            use_tools=False
        )

        answer = assistant_message.get("content", "").strip()

        return answer or "The AI could not generate an interpretation."

    except requests.exceptions.ConnectionError:
        raise ValueError(
            "Ollama is not running. Please start the Ollama service."
        )

    except requests.exceptions.Timeout:
        raise ValueError(
            "The AI model took too long to interpret the dataset."
        )

    except requests.exceptions.RequestException as exc:
        print("Ollama API error:", exc)
        raise ValueError(
            "Unable to communicate with the local AI model."
        )
