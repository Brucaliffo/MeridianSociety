# Phase VII ambient audio: missing sounds

No ambient audio is implemented, because no suitable licensed audio is available and nothing was bought.

## What was searched

- **Project content:** no `SoundWave`, `SoundCue` or `MetaSoundSource` assets anywhere in `Content/`, including the vendor packs `Victorian_House`, `VintageRoom`, `SICKA_mansion` and `Fab/Megascans`. The fire, rain and smoke assets are visual only (materials, textures, the `P_Fire` particle system).
- **Engine content:** `EngineSounds` holds only test tones, white noise and submix and reverb settings. The engine's Starter Content pack, which has a looping fire sound, is not installed with UE 5.9 here. The template feature packs (first person, third person and others) have no ambience.

## Sounds needed

| Sound | Character | Placement in the office | Notes |
|---|---|---|---|
| Rain against the windows | steady light rain on glass, drips from the sill, occasional gusts | two stereo or mono emitters on the window panes (x −75 and +75, y −250, z 170), attenuation about 6 m | loop of at least 60 s to avoid an audible repeat; a slight low-pass when facing away |
| Fireplace crackling | low, settled wood fire, sparse crackles, no loud pops | point emitter in the grate (x 265, y 120, z 40), attenuation about 5 m | matches the amber "burning low" fire of B4; 2–3 variations randomised |
| Distant London street, 1905 | horse hooves on setts, cart wheels, distant voices, a far church bell; no motor cars | stereo bed outside the windows, attenuated through the glass (low-pass about 2 kHz) | period-correct: avoid engines, horns and electric trams |
| Interior room tone | quiet air of a panelled room, faint clock tick from the longcase clock | 2D bed, very low level; clock as a point emitter at the longcase clock (x −208, y −214, z 150) | the tick could be a separate 1 s loop |

## Suggested sources, needing your approval

Free or already-owned libraries are preferable, for example Fab's free sound packs or the Epic Starter Content fire loop if it is added to the engine install. Before any import, licences need checking for commercial use. In the C++ prototype each sound would be an `AmbientSound` actor with a shared attenuation preset and a `Submix` with light room reverb. That needs no gameplay code.

No music or supernatural effects, as the brief asks.
