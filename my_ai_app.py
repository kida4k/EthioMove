"""Groq-powered journey assistant with a local offline fallback.

Set GROQ_API_KEY in the environment to enable the optional online assistant.
The key is never stored in the project or written to logs.
"""
import json
import os


class Assistant:
    """Answers using EthioMove's local transport data; falls back offline."""

    def __init__(self, db):
        self.db = db
        self.last_error = None

    def answer_offline(self, question):
        q = question.casefold()
        routes = self.db.get_routes()
        if any(k in q for k in ("fare", "price", "cost")):
            return "Illustrative fares (ETB):\n" + "\n".join(
                f'{r["name"]}: {r["fare"]:.2f}' for r in routes
            )
        if any(k in q for k in ("busy", "crowd", "capacity", "seat", "occupancy")):
            return (
                "Passenger levels shown in Fleet are simulated examples, not live "
                "passenger counts. Busy means the demo occupancy estimate is 75% or higher."
            )
        if "stop" in q:
            return "Current database stops: " + ", ".join(self.db.get_stops())
        if any(k in q for k in ("route", "bus", "travel", "journey", "from", "to")):
            return "Available routes in the local database:\n" + "\n".join(
                f'{r.get("code") or "—"}: {r["name"]} '
                f'({len(r["stops"])} stops, about {r["fare"]:.2f} ETB estimated)'
                for r in routes
            )
        return (
            "I can explain routes, transfers, estimated fares, stops and simulated "
            "passenger levels. Ask about a journey, route, stop or fare."
        )

    def _local_context(self):
        routes = []
        for route in self.db.get_routes():
            routes.append({
                "code": route.get("code") or "",
                "name": route.get("name") or "",
                "stops": route.get("stops", [])[:18],
                "estimated_fare_etb": route.get("fare", 0),
                "estimated_minutes": route.get("minutes", 0),
                "distance_km": route.get("distance_km", 0),
            })
        return {
            "routes": routes[:60],
            "stops": self.db.get_stops()[:350],
            "data_notes": [
                "Fares are estimates, not official operator tariffs.",
                "Vehicle positions and passenger occupancy are simulated, not live.",
                "Arrival times and live traffic are not available.",
            ],
        }

    def answer_api(self, question):
        self.last_error = None
        api_key = os.environ.get("GROQ_API_KEY", "").strip()
        if not api_key:
            self.last_error = "GROQ_API_KEY is not configured."
            return None

        try:
            from groq import Groq

            model = os.environ.get(
                "ETHIOMOVE_GROQ_MODEL", "openai/gpt-oss-20b"
            ).strip() or "openai/gpt-oss-20b"
            client = Groq(api_key=api_key, timeout=25.0)
            response = client.chat.completions.create(
                model=model,
                temperature=0.3,
                max_completion_tokens=700,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are EthioMove, a helpful assistant for an Addis Ababa "
                            "student public-transport prototype. Answer clearly and use "
                            "only the supplied local network data for specific routes, "
                            "stops and fares. Do not invent routes, stops, prices, "
                            "schedules or arrival times. Fares are estimates, not official "
                            "tariffs. Vehicle locations and passenger occupancy are "
                            "simulated, not live. If data is missing, say so. Give concise, "
                            "practical journey guidance."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            "LOCAL ETHIOMOVE DATA:\n"
                            + json.dumps(self._local_context(), ensure_ascii=False)
                            + "\n\nQUESTION:\n"
                            + question
                        ),
                    },
                ],
            )
            answer = response.choices[0].message.content
            if isinstance(answer, str) and answer.strip():
                return answer.strip()
            self.last_error = "The AI service returned an empty response."
            return None
        except ImportError:
            self.last_error = "The Groq package is not installed. Run: py -m pip install -r requirements.txt"
            return None
        except Exception as exc:
            # Keep diagnostics brief and never include request headers or the API key.
            error_name = type(exc).__name__
            message = str(exc).casefold()
            if "401" in message or "authentication" in message or "api key" in message:
                self.last_error = "Groq authentication failed; check that GROQ_API_KEY is valid."
            elif "model_permission_blocked_org" in message or ("403" in message and "model" in message):
                self.last_error = (
                    f"The Groq organization has not enabled model '{model}'. "
                    "Choose an enabled model with ETHIOMOVE_GROQ_MODEL."
                )
            elif "404" in message or "model_not_found" in message:
                self.last_error = f"Groq could not find model '{model}'. Check ETHIOMOVE_GROQ_MODEL."
            elif "rate" in message or "429" in message:
                self.last_error = "Groq rate limit reached; wait a little and try again."
            elif "timeout" in message or "timed out" in message:
                self.last_error = "The Groq request timed out. Check internet access and try again."
            elif "403" in message or "permission" in message:
                self.last_error = "Groq denied this request. Check the API key's access and model permissions."
            else:
                self.last_error = f"Groq connection failed ({error_name}). Check internet access and try again."
            return None
