# Creating Arthur Whitmore with the MetaHuman Creator (UE 5.9)

These steps need your Epic account and the cloud services of the MetaHuman Creator, so they are yours to do. They take
about 30–60 minutes. Menu labels may differ slightly in 5.9: look for the closest one.

**Before you start:** tell Claude you are opening the editor. Claude cannot compile C++ while the editor is open.

## 1. Enable the plugin

1. Open `MeridianSociety.uproject` in Unreal Editor 5.9.
2. **Edit → Plugins**, search «MetaHuman». Enable **MetaHuman Creator**; accept the dependencies it adds (MetaHuman
   SDK, RigLogic, Hair Strands and others).
3. Restart the editor when asked.

## 2. Create the character asset

1. In the Content Browser create the folder `Content/Meridian/Characters/Arthur`.
2. Right-click inside it → **MetaHuman → MetaHuman Character**. Name it `MHC_Arthur` and open it.
3. If asked, **sign in with your Epic account** and accept the MetaHuman terms. This is needed for presets, textures and
   rigging.

## 3. Face

Reference: **58 years old, English, lean, hollow cheeks, pronounced cheekbones, natural wrinkles, controlled eyes,
composed and authoritative.**

1. **Presets / Blend:** start from an older male preset, and blend two or three presets if one is not close enough.
2. **Sculpt:**
   - cheeks slightly hollow;
   - cheekbones a little forward;
   - jaw lean and well defined;
   - thin lips;
   - a straight, rather long nose.

   Avoid caricature: small moves.
3. **Skin:** age the skin with the slider, to around late 50s. Keep a pale complexion and few blemishes.
   - **Download / generate the high-resolution textures** when the Creator offers it.
   - If it asks for a resolution, choose **2k for the body and 4k for the face**, or the default.
4. **Eyes:** grey-blue or brown, not saturated.

## 4. Body

- Height about **180 cm**, lean build, narrow shoulders and no belly.
- Upright posture is handled at runtime; it does not need sculpting.

## 5. Grooms

| Groom | Choice |
|---|---|
| Hair | short, tidy, combed back. Grey with some darker strands («salt and pepper»), hairline slightly receding |
| **Moustache** | trimmed Edwardian (chevron or a small handlebar), grey like the hair |
| Eyebrows | grey, medium thickness |
| Beard | none |

If you are offered **Strands** or **Cards**, choose strands for the close-up. Claude will measure the cost and propose an
alternative if the GPU is tight.

## 6. Clothing (provisional)

Any dark, formal outfit available in the wardrobe: dark jacket or shirt and dark trousers. A real 1905 livery is not
needed now.

## 7. Rig — essential

**Auto-Rig → «Joints and Blendshapes»** (not «Joints only»). The micro-expressions depend on the blend shapes. It
runs on Epic's servers; wait until it finishes.

## 8. Assemble

1. **Assemble**, with the pipeline **«UE Cine»** or **«High»** quality if you are offered a choice. Do not choose the
   UEFN or Low options.
2. Output folder: `Content/Meridian/Characters/Arthur`.
3. When it finishes you should see an actor blueprint (`BP_MHC_Arthur` or similar) and the face and body meshes.

## 9. Check and close

1. Drag the blueprint into an empty level (**not** the production office) and check that he looks right. Do not save that
   level.
2. **File → Save All**, then close the editor.
3. Tell Claude «Arthur pronto», with any notes: what you did not find, or what you chose differently.

## If something blocks you

- No sign-in, rigging failing, or an option you cannot find: tell Claude what you see, ideally with a screenshot.
- Meanwhile the behaviour system goes on without the MetaHuman.
