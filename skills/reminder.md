# Skill: understand when to run a search
Turn the user's words into exactly one of these forms, and return only that line:
- daily HH:MM
- weekly DAY HH:MM   (DAY is mon, tue, wed, thu, fri, sat or sun)
- every N hours      (N from 1 to 168)
Use the 24-hour clock. "morning" is 09:00 and "evening" is 18:00.
If the words do not say when, return NONE.
