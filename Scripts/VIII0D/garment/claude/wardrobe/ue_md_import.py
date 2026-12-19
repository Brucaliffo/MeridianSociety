# Step 1 of the official flow: import the Marvelous USD into the Content Browser and list what it made.
import unreal as u, sys, json
J = json.load(open('C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/ClaudeWardrobe/mdvest/job.json'))
L = open(J['log'], 'w')
def w(*a): L.write(' '.join(str(x) for x in a) + '\n'); L.flush()
t = u.AssetImportTask(); t.filename = J['usd']; t.destination_path = J['dest']; t.automated = True; t.save = True; t.replace_existing = True
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
w('imported', list(t.get_editor_property('imported_object_paths')))
for p in u.EditorAssetLibrary.list_assets(J['dest'], True, False):
    a = u.load_asset(p); w(p, a.get_class().get_name())
    if isinstance(a, u.StaticMesh):
        w('   bounds', a.get_bounds(), 'sections', a.get_num_sections(0), 'mats', [str(m.get_editor_property('material_slot_name')) for m in a.get_editor_property('static_materials')])
L.close()
