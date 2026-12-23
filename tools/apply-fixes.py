#!/usr/bin/env python3
# Apply Billumia recovery fixes to TWRP source tree (run in twrp/ root).
import pathlib, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')
rec = root / 'bootable/recovery'

# 1. Kolkata timezone default (was CST6CDT in data.cpp)
p = rec / 'data.cpp'; s = p.read_text()
assert 'CST6CDT' in s
s = s.replace('"CST6CDT,M3.2.0,M11.1.0"', '"IST-5:30"')
s = s.replace('"CST6;CDT,M3.2.0,M11.1.0"', '"IST-5:30"')
s = s.replace('mPersist.SetValue(TW_TIME_ZONE_GUIDST, "1");',
              'mPersist.SetValue(TW_TIME_ZONE_GUIDST, "0");')
p.write_text(s); print('timezone IST-5:30 OK')

# 2. Factory reset yes-type (portrait theme)
p = rec / 'gui/theme/common/portrait.xml'; s = p.read_text()
old = """\t\t\t<slider>
\t\t\t\t<text>{@swipe_factory_reset=Swipe to Factory Reset}</text>
\t\t\t\t<actions>
\t\t\t\t\t<action function="set">tw_back=wipe</action>
\t\t\t\t\t<action function="set">tw_action=wipe</action>
\t\t\t\t\t<action function="set">tw_action_param=data</action>
\t\t\t\t\t<action function="set">tw_action_text1={@factory_resetting=Factory Reset...}</action>
\t\t\t\t\t<action function="set">tw_complete_text1={@factory_reset_complete=Factory Reset Complete}</action>
\t\t\t\t\t<action function="page">action_page</action>
\t\t\t\t</actions>
\t\t\t</slider>"""
new = """\t\t\t<slider>
\t\t\t\t<text>{@swipe_factory_reset=Swipe to Factory Reset}</text>
\t\t\t\t<actions>
\t\t\t\t\t<action function="set">tw_confirm_factory=</action>
\t\t\t\t\t<action function="page">factoryreset_yes</action>
\t\t\t\t</actions>
\t\t\t</slider>"""
assert old in s, 'factory slider not found'
s = s.replace(old, new)
anchor = '\t\t<page name="formatdata">'
yespage = open(pathlib.Path(__file__).with_name('factory_yes_page.xml')).read()
assert anchor in s
s = s.replace(anchor, yespage + anchor, 1)
p.write_text(s); print('factory yes-type OK')

# 3. Factory Reset BUTTON (no slider) -> yes-type page
p = rec / 'gui/theme/common/portrait.xml'; s = p.read_text()
old = """\t\t\t<slider>
\t\t\t\t<text>{@swipe_factory_reset=Swipe to Factory Reset}</text>
\t\t\t\t<actions>
\t\t\t\t\t<action function="set">tw_confirm_factory=</action>
\t\t\t\t\t<action function="page">factoryreset_yes</action>
\t\t\t\t</actions>
\t\t\t</slider>"""
new = """\t\t\t<button style="main_button_half_height_full_width">
\t\t\t\t<placement x="%indent%" y="%row20_y%"/>
\t\t\t\t<text>{@factory_reset_hdr=Factory Reset}</text>
\t\t\t\t<actions>
\t\t\t\t\t<action function="set">tw_confirm_factory=</action>
\t\t\t\t\t<action function="page">factoryreset_yes</action>
\t\t\t\t</actions>
\t\t\t</button>"""
assert old in s, 'factory slider (yes) not found'
s = s.replace(old, new)
p.write_text(s); print('factory button OK')

# 4. Recovery double-lock (Billumia): own PIN gate before decrypt/main
# 4a. GUI pages + Settings button
p = rec / 'gui/theme/common/portrait.xml'; s = p.read_text()
anchor = '\t\t<page name="formatdata">'
lockpages = open(pathlib.Path(__file__).with_name('bhlock_pages.xml')).read()
assert anchor in s and 'bhlock' not in s
s = s.replace(anchor, lockpages + anchor, 1)
old = """\t\t\t<button style="main_button_half_height">
\t\t\t\t<placement x="%center_x%" y="%row21a_y%"/>
\t\t\t\t<text>{@restore_defaults_btn=Restore Defaults}</text>"""
new = """\t\t\t<button style="main_button_half_height">
\t\t\t\t<placement x="%indent%" y="%row21a_y%"/>
\t\t\t\t<text>Recovery Lock</text>
\t\t\t\t<action function="page">bhlock_settings</action>
\t\t\t</button>

""" + old
assert old in s, 'restore defaults button not found'
s = s.replace(old, new, 1)
p.write_text(s); print('bhlock pages OK')

# 4b. C++ action declaration + registration + implementation
p = rec / 'gui/objects.hpp'; s = p.read_text()
assert 'int fileexists(std::string arg);' in s
s = s.replace('int fileexists(std::string arg);',
              'int fileexists(std::string arg);\n\tint bhlock(std::string arg);', 1)
p.write_text(s); print('bhlock decl OK')

p = rec / 'gui/action.cpp'; s = p.read_text()
assert 'ADD_ACTION(fileexists);' in s
s = s.replace('ADD_ACTION(fileexists);', 'ADD_ACTION(fileexists);\n\t\tADD_ACTION(bhlock);', 1)
impl = open(pathlib.Path(__file__).with_name('bhlock_action.cpp.txt')).read()
anchor = 'int GUIAction::fileexists(std::string arg)'
assert anchor in s
s = s.replace(anchor, impl + anchor, 1)
p.write_text(s); print('bhlock action OK')

# 4c. Boot gate: lock page before decrypt page / main GUI / MTP start
p = rec / 'twrp.cpp'; s = p.read_text()
old = '\tDecrypt_Page(skip_decryption, datamedia);'
new = ('\t// Billumia recovery lock: own PIN gate before decrypt and main GUI.\n'
       '\t// No PIN set -> page exits immediately. Wrong PIN -> stays locked.\n'
       '\tif (gui_startPage("bhlock", 1, 1) != 0) {\n'
       '\t\tLOGERR("Failed to start recovery lock GUI page.\\n");\n'
       '\t}\n' + old)
assert old in s and 'bhlock' not in s
s = s.replace(old, new, 1)
p.write_text(s); print('bhlock boot gate OK')
