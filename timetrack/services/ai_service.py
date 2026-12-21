import json
import logging
from flask import current_app

logger = logging.getLogger(__name__)


def build_search_ai_recommendation(
    source: str,
    destination: str,
    deadline: str,
    total_transit_mins: int,
    persona_label: str,
    matching_trains: list[dict],
    rejected_count: int,
    skipped_day_count: int,
) -> tuple[str, str]:
    """Return (recommendation_text, ai_mode)."""
    if not matching_trains:
        extra_note = f' ({skipped_day_count} train(s) do not run on the selected departure day.)' if skipped_day_count else ''
        fallback = (
            f'No scheduled trains from {source} to {destination} reach in time for your {deadline} deadline '
            f'after accounting for {total_transit_mins} mins ({persona_label}).{extra_note} '
            f'Consider travelling the evening prior or exploring an earlier route.'
        )
    else:
        top = matching_trains[0]
        fallback = (
            f"Top Option: {top['train_number']} {top['train_name']} (Dep {top['dep_time']} → Arr {top['arr_time']}). "
            f"With {total_transit_mins}m for {persona_label}, estimated venue arrival is {top['venue_arrival_time']} — "
            f"leaving {top['spare_minutes']}m of {top['risk_tag']} buffer before {deadline} "
            f"(tolerates up to +{top['max_tolerable_delay_mins']}m delay)."
        )

    api_key = current_app.config.get('GEMINI_API_KEY', '').strip()
    if not api_key:
        return fallback, 'rule-based-fallback'

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=12000))
        compact = [
            {
                'train': f"{t['train_number']} {t['train_name']}",
                'dep': t['dep_time'],
                'arr': t['arr_time'],
                'venue_arr': t['venue_arrival_time'],
                'spare_mins': t['spare_minutes'],
                'risk': t['risk_tag'],
            }
            for t in matching_trains[:3]
        ]
        prompt = (
            f'Passenger route: {source} to {destination}. Hard venue deadline: {deadline}. '
            f'Total last-mile + reporting buffer: {total_transit_mins} mins ({persona_label}). '
            f'Qualifying scheduled trains (NOT live GPS): {json.dumps(compact)}. '
            f'Late trains filtered out: {rejected_count}. Non-operating trains skipped: {skipped_day_count}. '
            f'Give a crisp 2-3 sentence recommendation citing the best train, exact spare buffer, and delay resilience. '
            f'Do NOT invent live status, PNR, platform numbers, or ticket availability.'
        )
        response = client.models.generate_content(
            model=current_app.config.get('GEMINI_MODEL', 'gemini-2.5-flash'),
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.3, max_output_tokens=220),
        )
        text = (response.text or '').strip()
        if text:
            return text, 'gemini'
    except Exception:
        logger.exception('Gemini recommendation request failed; using fallback.')
    return fallback, 'rule-based-fallback'


def generate_assistant_fallback(question: str, context: dict | None = None) -> str:
    q = (question or '').lower()
    ctx_note = ''
    if context and context.get('source') and context.get('destination'):
        ctx_note = (
            f"\n\n📌 Current Planned Journey Context: {context.get('source')} → {context.get('destination')}"
            + (f" (Deadline {context.get('deadline')})" if context.get('deadline') else '')
            + '.'
        )

    if any(k in q for k in ['pnr', 'confirmed', 'waitlist', 'wl', 'rac']):
        return (
            '🎫 PNR & Ticket Status Guidance:\n\n'
            'I do not have access to live PNR records unless an authorized railway API is connected. '
            'Never share your 10-digit PNR publicly. Use the official Indian Railways / IRCTC portal '
            'or our PNR Assistant tab (Demo Preview mode) to organize your saved journey details.' + ctx_note
        )
    if any(k in q for k in ['live', 'platform', 'where is', 'running late', 'gps']):
        return (
            '📍 Live Running Status & Platforms:\n\n'
            'Live GPS train positions and real-time platform numbers are currently unavailable in offline timetable mode. '
            'Please verify live status on NTES / RailMadad (139) before boarding. '
            'Meanwhile, use the Delay Intelligence tab to test how +15m to +120m delays affect your deadline buffer.' + ctx_note
        )
    if any(k in q for k in ['checklist', 'pack', 'exam', 'document', 'admit']):
        return (
            '✅ High-Stakes Railway Travel Checklist:\n\n'
            '• Printed & digital ticket / IRCTC SMS + original Govt. Photo ID\n'
            '• Exam admit card / interview invite / hospital OPD slip\n'
            '• Power bank, phone charger, offline station map & water bottle\n'
            '• Pre-check cab pickup exit (e.g. Ajmeri Gate vs Paharganj at NDLS)\n'
            '• Keep at least 60m spare buffer + persona gate/check-in buffer' + ctx_note
        )
    if any(k in q for k in ['pune', 'csmt', 'mumbai', 'sinhagad', 'deccan queen']):
        return (
            '🚄 Pune Jn ↔ Mumbai CSMT Corridor (Scheduled Timetable):\n\n'
            '• 11010 Sinhagad Express: 06:05 → 09:55 (Daily, CC/2S). For 12:00 PM deadline + 45m transit → 80m spare (Safe).\n'
            '• 12124 Deccan Queen SF: 07:15 → 10:25 (Daily, CC/2S). For 12:00 PM deadline + 45m transit → 50m spare (Tight).\n'
            '• Return options: 12127 Intercity (06:40 → 09:57) and 12123 Deccan Queen Up (17:10 → 20:25).\n'
            'Note: Scheduled times only — verify live status on NTES before departure.' + ctx_note
        )
    if any(k in q for k in ['kota', 'jee', 'neet', 'aspirant']):
        return (
            '🎓 Kota Jn ↔ New Delhi (JEE/NEET Corridor):\n\n'
            '• 12951 Tejas Rajdhani: 03:20 → 08:32 (Daily, 1A/2A/3A). Best for morning reporting.\n'
            '• 12059 Jan Shatabdi: 05:55 → 12:30 (Daily, CC/2S). Best for afternoon shifts.\n'
            '• Return: 12952 Tejas Rajdhani (NDLS 16:55 → KOTA 21:35).\n'
            'Tip: Use the Exam Centre (+30m gate closure) persona preset in Deadline Planner.' + ctx_note
        )
    if any(k in q for k in ['buffer', 'delay', 'safety', 'flight', 'interview', 'hospital', 'margin']):
        return (
            '⏱️ Recommended Safety Buffers (TimeTrack Rail Framework):\n\n'
            '• Exam Centre: +30m mandatory gate buffer + aim for 60m+ spare (Safe).\n'
            '• Flight Connection: +60m check-in/bag-drop buffer + consider arriving 2–3 hrs prior.\n'
            '• Hospital OPD: +25m registration/token buffer.\n'
            '• Job Interview: +20m security badge & reception buffer.\n'
            '• Business Meeting: +15m buffer.\n'
            'Use the Delay Stress-Test Slider or Delay Intelligence matrix to inspect resilience.' + ctx_note
        )
    return (
        '✨ TimeTrack Rail Travel Assistant (Offline Mode):\n\n'
        f'You asked: "{question}"\n\n'
        'I can help compare scheduled train options, explain deadline buffers, stress-test delay scenarios, '
        'build exam/interview travel checklists, and guide station transfers across our 9 bidirectional corridors.\n\n'
        'Configure GEMINI_API_KEY on the backend to enable live Gemini 2.5 Flash responses.' + ctx_note
    )


def answer_assistant_question(question: str, context: dict | None = None) -> tuple[str, str]:
    """Return (reply_text, mode). Never exposes API keys or fabricates live railway data."""
    fallback = generate_assistant_fallback(question, context)
    api_key = current_app.config.get('GEMINI_API_KEY', '').strip()
    if not api_key:
        return fallback, 'rule-based-fallback'

    try:
        from google import genai
        from google.genai import types

        ctx_block = ''
        if context:
            safe_ctx = {
                k: context.get(k)
                for k in ('source', 'destination', 'journey_date', 'deadline', 'venue_travel_minutes', 'persona', 'top_trains')
                if context.get(k)
            }
            if safe_ctx:
                ctx_block = f'\nStructured planner context supplied by app: {json.dumps(safe_ctx)[:1800]}\n'

        client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=20000))
        response = client.models.generate_content(
            model=current_app.config.get('GEMINI_MODEL', 'gemini-2.5-flash'),
            contents=f'{ctx_block}User question: {question}',
            config=types.GenerateContentConfig(
                system_instruction=(
                    'You are TimeTrack Rail AI, India\'s intelligent railway journey companion. '
                    'Reply clearly and concisely. Use the supplied journey context when present. '
                    'CRITICAL: Never fabricate live train GPS status, PNR status, confirmed bookings, '
                    'ticket prices, or real-time platform numbers. If live data is unavailable, clearly state so.'
                ),
                temperature=0.35,
                max_output_tokens=500,
            ),
        )
        answer = (response.text or '').strip()
        if answer:
            return answer, 'gemini'
    except Exception:
        logger.exception('Gemini assistant request failed; using fallback.')
    return fallback, 'rule-based-fallback'
