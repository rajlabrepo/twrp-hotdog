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

# 5. Kolkata timezone: GUI list entry + matching defaults (not prop-only).
#    setguitimezone builds Zone + ":" + offset -> IST-5 + :30 = IST-5:30.
p = rec / 'data.cpp'; s = p.read_text()
s = s.replace('mPersist.SetValue(TW_TIME_ZONE_GUISEL, "IST-5:30");',
              'mPersist.SetValue(TW_TIME_ZONE_GUISEL, "IST-5;ISTDT");')
s = s.replace('mPersist.SetValue(TW_TIME_ZONE_GUIOFFSET, "0");',
              'mPersist.SetValue(TW_TIME_ZONE_GUIOFFSET, "30");')
assert 'IST-5;ISTDT' in s and 'TW_TIME_ZONE_GUIOFFSET, "30"' in s
p.write_text(s); print('timezone defaults OK')
p = rec / 'gui/theme/common/portrait.xml'; s = p.read_text()
anchor = '<listitem name="{@utcp6=(UTC +6) Almaty, Dhaka, Colombo}">TASHST-6;TASHDT</listitem>'
assert anchor in s and 'Kolkata' not in s
s = s.replace(anchor, '<listitem name="(UTC +5:30) Kolkata, New Delhi">IST-5;ISTDT</listitem>\n\t\t\t\t' + anchor, 1)
# 6. Factory Reset spacing: half-height button is 192px; row18a+192 overlaps
#    row20. Move Advanced/Format up to row17a, Factory down to row21a.
s = s.replace('<placement x="%indent%" y="%row18a_y%"/>\n\t\t\t\t<text>{@advanced_wipe_btn=Advanced Wipe}</text>',
              '<placement x="%indent%" y="%row17a_y%"/>\n\t\t\t\t<text>{@advanced_wipe_btn=Advanced Wipe}</text>', 1)
s = s.replace('<placement x="%center_x%" y="%row18a_y%"/>\n\t\t\t\t<text>{@format_data_btn=Format Data}</text>',
              '<placement x="%center_x%" y="%row17a_y%"/>\n\t\t\t\t<text>{@format_data_btn=Format Data}</text>', 1)
s = s.replace('<placement x="%indent%" y="%row20_y%"/>\n\t\t\t\t<text>{@factory_reset_hdr=Factory Reset}</text>',
              '<placement x="%indent%" y="%row21a_y%"/>\n\t\t\t\t<text>{@factory_reset_hdr=Factory Reset}</text>', 1)
assert 'Kolkata, New Delhi' in s
p.write_text(s); print('timezone list + factory spacing OK')

# 7. Advanced Wipe: logical (super) partitions must stay wipeable in GUI.
#    Prepare_Super_Volume called Set_Can_Be_Wiped(false), overriding
#    wipeingui in twrp.flags -> System/Vendor/etc missing from list.
p = rec / 'partitionmanager.cpp'; s = p.read_text()
old = '\ttwrpPart->Set_Can_Be_Backed_Up(false);\n\ttwrpPart->Set_Can_Be_Wiped(false);'
assert old in s
s = s.replace(old, '\ttwrpPart->Set_Can_Be_Backed_Up(false);\n\t// Billumia: keep wipeingui from twrp.flags for logical partitions', 1)
p.write_text(s); print('super wipe OK')

# 8. Metadata must never be a wipe tick (metadata-encryption keys live there).
p = rec / 'partition.cpp'; s = p.read_text()
old = '\t} else if (Mount_Point == "/metadata") {\n\t\t\tDisplay_Name = "Metadata";'
assert old in s
s = s.replace(old, '\t} else if (Mount_Point == "/metadata") {\n\t\t\tWipe_Available_in_GUI = false;\n\t\t\tCan_Be_Wiped = false;\n\t\t\tDisplay_Name = "Metadata";', 1)
p.write_text(s); print('metadata wipe guard OK')

# 9. Manage Partitions entry in TWRP Advanced page (TWRP UI, OrangeFox feature):
#    opens Advanced Wipe list where Repair/Change File System lives.
p = rec / 'gui/theme/common/portrait.xml'; s = p.read_text()
anchor = '<listitem name="{@reload_theme_btn=Reload Theme}">'
assert anchor in s and 'Manage Partitions' not in s
s = s.replace(anchor, '''<listitem name="Manage Partitions">
\t\t\t\t\t<actions>
\t\t\t\t\t\t<action function="set">partitionlisterror=0</action>
\t\t\t\t\t\t<action function="page">advancedwipe</action>
\t\t\t\t\t</actions>
\t\t\t\t</listitem>
\t\t\t\t''' + anchor, 1)
p.write_text(s); print('manage partitions OK')

# 10. Dalvik label: A/B has no cache partition; Dalvik/Cache is one entry.
p = rec / 'gui/theme/common/languages/en.xml'; s = p.read_text()
import re as _re
s2 = _re.sub(r'(<string name="dalvik">)[^<]*(</string>)', r'\g<1>Dalvik / Cache\g<2>', s)
assert s2 != s, 'dalvik string not found'
p.write_text(s2); print('dalvik/cache label OK')
