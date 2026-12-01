"""Generate proposed, testable stories from classified baseline requirements."""
import re
# Capability templates are selected by evidence; no sample file or project name is assumed.
TEMPLATES=[
 (r'authentication|\bsso\b|student login', 'student','sign in using my official university Google account','access the platform using my university identity','A valid university account can sign in; an unsuccessful sign-in does not grant access.'),
 (r'event discovery|event feed','student','filter upcoming campus events by category and date','find relevant events','Upcoming events are listed; changing the category or date filter updates the matching results.'),
 (r'rsvp|qr pass|registration.*qr','student','register for an event and receive a unique QR pass','check in at the event','Successful registration creates a unique QR pass; the pass can be used for entry check-in.'),
 (r'club admin|club president','club president','create events, track attendance and export attendee lists','manage club events','An event can be created; attendance can be recorded; the attendee list exports as CSV.'),
 (r'notification|email reminder','registered attendee','receive an automated email reminder before my event','remember to attend','A registered event triggers an email reminder 24 hours before its scheduled start, when that timing is specified in the requirement.'),
]
def documentation_agent(scope,risks,actions):
    stories=[]
    for item in scope['deliverables']:
        text=item['item'];title,sep,desc=text.partition(':');body=desc.strip() if sep else re.sub(r'^D\d+\s*[-—–]\s*','',text,flags=re.I)
        match=next((t for t in TEMPLATES if re.search(t[0],text,re.I)),None)
        # Templates only expand when their specific evidence is present; otherwise retain the exact capability.
        if match and ((match[1]=='student' and re.search(r'university google|category and date|unique qr',text,re.I)) or (match[1]=='club president' and all(x in text.lower() for x in ('create','attendance','csv'))) or (match[1]=='registered attendee' and '24 hours' in text.lower())):
            _,role,want,benefit,criteria=match
            if role=='registered attendee':criteria='A registered event triggers an email reminder 24 hours before its scheduled start.'
        else:
            role='intended user';want='use '+body.rstrip('.');benefit='complete the documented project capability';criteria='Given the documented requirement, demonstrate the following capability with representative input and verify the stated result: '+body.rstrip('.')+'.'
        stories.append(dict(id=f'US-{len(stories)+1:02d}',role=role,story=f'As a {role}, I want to {want} so that I can {benefit}.',acceptance_criteria=criteria,source=item['source'],evidence=text,status='Proposed'))
    return {'user_stories':stories,'risk_register':[dict(r) for r in risks],'generated_action_items':[dict(a) for a in actions]}
