# Phase VIII-0B — Physical requests

**Principle.** The Director decides whether a character accepts a request, using rules in `DecideRequest`. The model is then told what was decided and only phrases it. When the request is accepted, the action really happens in Unreal; when it is refused, or not supported, the model is told not to pretend to do it.

## Supported (existing capabilities: grid A* movement, turning to face, NPC speech)

| Player says (examples) | Kind | Rule | Unreal action |
|---|---|---|---|
| «Avvicinatevi», «Venite qui» | approach | accepted unless irritation ≥ 4 | `AMeridianNPCController::Errand("approach")`: walks to within ~1 m of the player, faces him, goes back to listening |
| «Aspettatemi vicino alla porta» | wait_door | refused if irritation ≥ 4, or if the character guards a secret in the room and irritation < 3 | `Errand("wait_door")`: walks to the study door (−232, 70), waits 90 s, then resumes its routine; the conversation ends |
| «Andatevene», «Lasciateci soli», «Potete andare» | leave | accepted (with cold words when irritated); Arthur refuses while the letter is not told and irritation < 3 («non vuole lasciare un estraneo tra le carte del padrone») | `Errand("leave")`: walks to the door, waits 60 s, then resumes its routine |
| «Potreste chiamare la cameriera?», «Fate venire Mr Whitmore» | call_other | refused if irritation ≥ 4 or if the other character is already within 2.5 m («è già qui») | the other character gets `Errand("summoned")`: walks to the player, says its «summoned» line («Mi avete fatto chiamare?» / «Mi avete chiamata?», or the model's own), waits 25 s |
| end of patience (irritation 5) | — | automatic | one closing line, `Errand("leave")`, the question box closes, and the character refuses to talk for 60 s |

## Not representable, so always refused without pretending

- **Leaving the room or the house.** There is no space beyond the study door: «andarsene» means going to the doorway.
- **Bringing, carrying or handing over objects.** Tea, a glass, documents.
- **Sitting, opening, closing or lighting.** Doors, windows, lamps.
- **Anything a mannequin cannot show.** Singing, dancing, gestures.

For these the line is classified `unsupported` and the model is told: «rifiuta, rimanda o scherzaci su, ma non dire che la stai facendo e non fingere di farla». In the tests: «Portatemi un tè» → «Non posso, signore. La cameriera è occupata.», with no errand recorded.

## What would be needed next

- An exit volume beyond the door (a corridor) so that «andatevene» can mean leaving the room.
- An object hand-off action in the Director catalogue (`give`), with an attach socket on the mannequin.
- Seated and idle-gesture animations; today there are only the idle and walk loops.
- Request lexicons are Italian keyword lists. Paraphrases the lists do not cover are treated as ordinary conversation, and the model then must not claim to act (the guidance forbids describing actions). They are listed in `Conversation.json` → `requests` and can be extended without rebuilding.
