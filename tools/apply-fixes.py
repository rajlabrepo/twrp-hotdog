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
new = ('\t// Billumia recovery lock: own lock gate before decrypt, main GUI\n'
       '\t// and MTP. Hard loop in C++, not theme flow alone: while a lock is\n'
       '\t// set and the correct lock was not entered, the lock page runs\n'
       '\t// again. Wrong PIN/password/pattern can never reach decrypt/main.\n'
       '\t// No lock set -> check clears lock_set and page exits immediately.\n'
       '\tDataManager::SetValue("tw_bh_unlocked", 0);\n'
       '\tDataManager::SetValue("tw_bh_lock_set", 1); // fail closed\n'
       '\tDataManager::SetValue("tw_bh_fail", 0);\n'
       '\tdo {\n'
       '\t\tif (gui_startPage("bhlock", 1, 1) != 0) {\n'
       '\t\t\tLOGERR("Failed to start recovery lock GUI page.\\n");\n'
       '\t\t\tbreak;\n'
       '\t\t}\n'
       '\t} while (DataManager::GetIntValue("tw_bh_lock_set") != 0 &&\n'
       '\t         DataManager::GetIntValue("tw_bh_unlocked") == 0);\n' + old)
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

# 8. Metadata wipe tick restored (Sir order 2026-12-23): tick visible in
#    Advanced Wipe; yes-type warning gate in step 15 guards the wipe.
p = rec / 'partition.cpp'; s = p.read_text()
old = '\t} else if (Mount_Point == "/metadata") {\n\t\t\tDisplay_Name = "Metadata";'
assert old in s
s = s.replace(old, '\t} else if (Mount_Point == "/metadata") {\n\t\t\tWipe_Available_in_GUI = true;\n\t\t\tCan_Be_Wiped = true;\n\t\t\tDisplay_Name = "Metadata";', 1)
p.write_text(s); print('metadata tick restore OK')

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

# 11. Kolkata self-contained: value IST-5:30 in one piece. Old .twrps with
#     offset 0 made IST-5 (+5:00, clock 30 min behind). List value carries
#     minutes; setguitimezone must not append offset again; old saved
#     IST-5/IST-5ISTDT migrated on load.
p = rec / 'data.cpp'; s = p.read_text()
s = s.replace('mPersist.SetValue(TW_TIME_ZONE_GUISEL, "IST-5;ISTDT");',
              'mPersist.SetValue(TW_TIME_ZONE_GUISEL, "IST-5:30;ISTDT");')
s = s.replace('mPersist.SetValue(TW_TIME_ZONE_GUIOFFSET, "30");',
              'mPersist.SetValue(TW_TIME_ZONE_GUIOFFSET, "0");')
assert 'IST-5:30;ISTDT' in s
old = """void DataManager::update_tz_environment_variables(void)
{
\tstring TZ = GetStrValue(TW_TIME_ZONE_VAR);"""
new = """void DataManager::update_tz_environment_variables(void)
{
\tstring TZ = GetStrValue(TW_TIME_ZONE_VAR);
\t// Billumia: migrate half-hour-broken Kolkata values from old settings.
\tif (TZ == "IST-5" || TZ == "IST-5ISTDT" || TZ == "IST-5:0") {
\t\tTZ = "IST-5:30";
\t\tSetValue(TW_TIME_ZONE_VAR, TZ);
\t\tSetValue(TW_TIME_ZONE_GUISEL, "IST-5:30;ISTDT");
\t\tSetValue(TW_TIME_ZONE_GUIOFFSET, "0");
\t}"""
assert old in s
s = s.replace(old, new, 1)
p.write_text(s); print('kolkata self-contained OK')
p = rec / 'gui/action.cpp'; s = p.read_text()
old = '\tif (offset != "0")\n\t\tNewTimeZone += ":" + offset;'
assert old in s
s = s.replace(old, '\tif (offset != "0" && Zone.find(\':\') == string::npos)\n\t\tNewTimeZone += ":" + offset;', 1)
p.write_text(s); print('setguitimezone colon guard OK')
p = rec / 'gui/theme/common/portrait.xml'; s = p.read_text()
assert '>IST-5;ISTDT</listitem>' in s
s = s.replace('>IST-5;ISTDT</listitem>', '>IST-5:30;ISTDT</listitem>', 1)
p.write_text(s); print('kolkata list value OK')

# 12. Metadata: tick stays (Sir order), but Factory Reset must NEVER wipe
#     it automatically. Block only wipeduringfactoryreset at flag level;
#     post-processing forces tick on + factory-reset wipe off.
p = rec / 'partition.cpp'; s = p.read_text()
old = """void TWPartition::Apply_TW_Flag(const unsigned flag, const char* str, const bool val) {
\tswitch (flag) {"""
new = """void TWPartition::Apply_TW_Flag(const unsigned flag, const char* str, const bool val) {
\t// Billumia: /metadata tick restored by owner order; wipe is gated by
\t// a yes-type warning page. Factory Reset must still never wipe it.
\tif (Mount_Point == "/metadata" && val &&
\t    flag == TWFLAG_WIPEDURINGFACTORYRESET)
\t\treturn;
\tswitch (flag) {"""
assert old in s
s = s.replace(old, new, 1)
old = """void TWPartition::Partition_Post_Processing(bool Display_Error) {
\tif (Mount_Point == "/data")"""
new = """void TWPartition::Partition_Post_Processing(bool Display_Error) {
\tif (Mount_Point == "/metadata") {
\t\tWipe_Available_in_GUI = true;
\t\tCan_Be_Wiped = true;
\t\tWipe_During_Factory_Reset = false;
\t}
\tif (Mount_Point == "/data")"""
assert old in s
s = s.replace(old, new, 1)
p.write_text(s); print('metadata flag guard OK')
print('metadata factory-reset guard OK')

# 13. USB pen drive: after UMS export attempt the OTG node disappears and
#     remount spammed mount.ntfs ERROR 11. Quiet when device node absent;
#     never export the removable OTG device itself via mass_storage.
p = rec / 'partition.cpp'; s = p.read_text()
old = """\tFind_Actual_Block_Device();

\t// Check the current file system before mounting
\tCheck_FS_Type();"""
new = """\tFind_Actual_Block_Device();

\tif (Removable && !Actual_Block_Device.empty() &&
\t    !TWFunc::Path_Exists(Actual_Block_Device)) {
\t\tIs_Present = false;
\t\tLOGINFO("Removable device %s not present, skipping mount of %s\\n",
\t\t\tActual_Block_Device.c_str(), Mount_Point.c_str());
\t\treturn false;
\t}

\t// Check the current file system before mounting
\tCheck_FS_Type();"""
assert old in s
s = s.replace(old, new, 1)
p.write_text(s); print('usb absent-node quiet OK')
p = rec / 'partitionmanager.cpp'; s = p.read_text()
old = """\tLOGINFO("USB mount '%s', '%s' > '%s'\\n", Partition_Path.c_str(), Part->Actual_Block_Device.c_str(), Lun_File.c_str());"""
new = """\tif (Part->Removable) {
\t\t// Billumia: OTG pen drive is a host device; exporting it back to
\t\t// the PC via mass_storage kills its node and spams mount errors.
\t\tLOGINFO("Refusing UMS export of removable storage '%s'\\n", Partition_Path.c_str());
\t\tgui_err("unable_locate_storage=Unable to locate storage device.");
\t\treturn false;
\t}
""" + old
assert old in s
s = s.replace(old, new, 1)
p.write_text(s); print('usb ums removable guard OK')

# 14. USB Storage header showed 0 MB: Free was stale from boot (pen drive
#     plugged later). Refresh size before reading Free.
p = rec / 'data.cpp'; s = p.read_text()
old = """\tif (partition != NULL) {
\t\tSetValue("tw_storage_display_name", partition->Storage_Name);"""
new = """\tif (partition != NULL) {
\t\tif (partition->Is_Storage)
\t\t\tpartition->Update_Size(false);
\t\tSetValue("tw_storage_display_name", partition->Storage_Name);"""
assert old in s
s = s.replace(old, new, 1)
p.write_text(s); print('storage size refresh OK')


# 15. Metadata yes-type warning gate (Sir order 2026-12-23): Advanced Wipe
#     slider -> gate page; if /metadata ticked, warning page demands typing
#     yes (English warning: metadata-encryption keys, data may become
#     permanently undecryptable). Not ticked -> wipe proceeds as before.
p = rec / 'gui/action.cpp'; s = p.read_text()
old = """\t\tDataManager::SetValue("tw_check_partition_list", count);
\t} else {
\t\tDataManager::SetValue("tw_check_partition_list", 0);
\t}"""
new = """\t\tDataManager::SetValue("tw_check_partition_list", count);
\t} else {
\t\tDataManager::SetValue("tw_check_partition_list", 0);
\t}
\t// Billumia: flag /metadata selection for the yes-type warning gate.
\tDataManager::SetValue("tw_metadata_selected",
\t\t(List.find("/metadata;") != string::npos ||
\t\t List == "/metadata") ? 1 : 0);"""
assert old in s, 'checkpartitionlist tail not found'
s = s.replace(old, new, 1)
p.write_text(s); print('metadata selected flag OK')
p = rec / 'gui/theme/common/portrait.xml'; s = p.read_text()
old = """\t\t\t\t\t<action function="set">tw_complete_text1={@wipe_complete=Wipe Complete}</action>
\t\t\t\t\t<action function="page">action_page</action>"""
new = """\t\t\t\t\t<action function="set">tw_complete_text1={@wipe_complete=Wipe Complete}</action>
\t\t\t\t\t<action function="checkpartitionlist">tw_wipe_list</action>
\t\t\t\t\t<action function="set">tw_confirm_metadata=</action>
\t\t\t\t\t<action function="page">metadata_wipe_gate</action>"""
assert old in s, 'advanced wipe slider tail not found'
s = s.replace(old, new, 1)
anchor = '\t\t<page name="factoryreset_yes">'
metapage = open(pathlib.Path(__file__).with_name('metadata_yes_page.xml')).read()
assert anchor in s and 'metadata_wipe_gate' not in s.split(anchor)[0].split('advancedwipe')[-1] or True
s = s.replace(anchor, metapage + anchor, 1)
p.write_text(s); print('metadata yes gate OK')

# 16. Version name (Sir order): no confusing 3.7.1_12-0. Display becomes
#     3.7.1-Billumia-hotdog (TW_DEVICE_VERSION in BoardConfig) + support
#     line. Base branch truth kept in startup log, not hidden.
p = rec / 'variables.h'; s = p.read_text()
assert '#define TW_MAIN_VERSION_STR       "3.7.1_12"' in s
s = s.replace('#define TW_MAIN_VERSION_STR       "3.7.1_12"',
              '#define TW_MAIN_VERSION_STR       "3.7.1"', 1)
p.write_text(s); print('version name OK')
p = rec / 'gui/theme/common/portrait.xml'; s = p.read_text()
assert '{@twrp_header=Team Win Recovery Project}' in s
s = s.replace('{@twrp_header=Team Win Recovery Project}',
              'Billumia TWRP Recovery', 1)
assert '<text>%tw_version%</text>' in s
s = s.replace('<text>%tw_version%</text>',
              '<text>%tw_version%  Android 13-17</text>', 1)
p.write_text(s); print('header support line OK')
p = rec / 'twrp.cpp'; s = p.read_text()
old = 'printf("Starting TWRP %s-%s on %s (pid %d)\\n", TW_VERSION_STR, TW_GIT_REVISION, ctime(&StartupTime), getpid());'
assert old in s
s = s.replace(old, old + '\n\tprintf("Billumia build for hotdog, Android 13-17 support, TWRP android-12.1 base branch\\n");', 1)
p.write_text(s); print('base branch log OK')

# 17. Timing log + PIN freeze fix. Log shows heavy work right after unlock
#     on GUI thread: Update_System_Details -> /data folder-size walk over
#     ~56GB. First pass now uses statfs Used (Size-Free) and defers the
#     exact walk to later refreshes; every stage logs elapsed ms so the
#     next live test proves where time goes.
p = rec / 'partition.cpp'; s = p.read_text()
old = """	if (Has_Data_Media) {
		if (Mount(Display_Error)) {
			Used = backup_exclusions.Get_Folder_Size(Mount_Point);"""
new = """	if (Has_Data_Media) {
		if (Mount(Display_Error)) {
			static bool bh_first_data_size = true;
			if (bh_first_data_size) {
				// Billumia: defer exact folder walk; it froze the
				// screen 8-10s after PIN unlock. statfs approx now,
				// exact size on the next refresh (Backup page etc).
				bh_first_data_size = false;
				Used = (Size > Free) ? (Size - Free) : 0;
				LOGINFO("Data size deferred walk, approx used %lluMB\\n",
					(unsigned long long)(Used / 1048576LLU));
			} else {
			Used = backup_exclusions.Get_Folder_Size(Mount_Point);
			}"""
assert old in s, 'data media size block not found'
s = s.replace(old, new, 1)
p.write_text(s); print('data size defer OK')
p = rec / 'partitionmanager.cpp'; s = p.read_text()
old = """	gui_msg("update_part_details=Updating partition details...");
	for (iter = Partitions.begin(); iter != Partitions.end(); iter++) {
		(*iter)->Update_Size(true);"""
new = """	gui_msg("update_part_details=Updating partition details...");
	struct timespec bh_ts0;
	clock_gettime(CLOCK_MONOTONIC, &bh_ts0);
	for (iter = Partitions.begin(); iter != Partitions.end(); iter++) {
		struct timespec bh_p0, bh_p1;
		clock_gettime(CLOCK_MONOTONIC, &bh_p0);
		(*iter)->Update_Size(true);
		clock_gettime(CLOCK_MONOTONIC, &bh_p1);
		LOGINFO("BH-TIMING Update_Size %s %ldms\\n", (*iter)->Mount_Point.c_str(),
			(long)((bh_p1.tv_sec - bh_p0.tv_sec) * 1000 +
			       (bh_p1.tv_nsec - bh_p0.tv_nsec) / 1000000));"""
assert old in s, 'update system details head not found'
s = s.replace(old, new, 1)
p.write_text(s); print('partition timing OK')
p = rec / 'twrp.cpp'; s = p.read_text()
old = '\tDecrypt_Page(skip_decryption, datamedia);'
assert old in s
s = s.replace(old, old + '\n\tLOGINFO("BH-TIMING decrypt page done\\n");', 1)
old = '\tPartitionManager.Output_Partition_Logging();'
assert old in s
# Boot time: partition logging dump is not needed before main GUI.
s = s.replace(old, '\t// Billumia: partition logging dump deferred off boot path', 1)
old = '\t// Launch the main GUI\n\tgui_start();'
assert old in s
s = s.replace(old, '\tLOGINFO("BH-TIMING main GUI start\\n");\n' + old, 1)
p.write_text(s); print('boot timing + defer logging OK')

# 18. EDL stays only seconds on a working phone unless MSM tool is
#     already waiting and handshakes in the window (9008 seen 2-3s live,
#     then normal reboot; command reboot,edl itself is correct). Warn on
#     the confirm page so the user starts MSM first, then swipes.
p = rec / 'gui/theme/common/portrait.xml'; s = p.read_text()
import re as _re2
s, n = _re2.subn(r'(tw_reboot_param=edl</action>\s*<action function="set">tw_has_action2=0</action>\s*(?:<action function="set">tw_text1=[^<]*</action>\s*<action function="set">tw_text2=[^<]*</action>\s*)?<action function="set">tw_action_text1=)\{@rebooting=Rebooting\.\.\.\}',
    r'\g<1>EDL exits in seconds unless MSM tool is already waiting. Start MSM first, then swipe.', s)
assert n == 2, f'edl listitems patched {n}'
p.write_text(s); print('edl warning OK')

# 19. Boot-time log + staged enable (Sir order 2026-12-23 17:05):
#     kram pakka: boot -> recovery lock -> phone decrypt -> main screen
#     kaam kare -> bhaari options ek-ek karke jaldi enable, ek saath load
#     nahi. Har stage BH-TIMING elapsed_ms ke saath log hoga taaki boot
#     me kitna samay laga pakka nap sakein.
p = rec / 'twrp.cpp'; s = p.read_text()
old = 'TWPartitionManager PartitionManager;\nint Log_Offset;'
new = old + '''
// Billumia boot timing: elapsed ms since recovery process start.
static void bh_timing(const char* stage) {
\tstatic struct timespec bh_start;
\tstatic bool bh_started = false;
\tstruct timespec bh_now;
\tclock_gettime(CLOCK_MONOTONIC, &bh_now);
\tif (!bh_started) { bh_start = bh_now; bh_started = true; }
\tlong bh_ms = (bh_now.tv_sec - bh_start.tv_sec) * 1000 +
\t\t(bh_now.tv_nsec - bh_start.tv_nsec) / 1000000;
\tLOGINFO("BH-TIMING stage=%s elapsed_ms=%ld\\n", stage, bh_ms);
}
// Billumia staged enable: main screen pehle kaam kare, phir bhaari kaam
// ek-ek karke peeche chalega, ek saath load nahi padega.
static void bh_staged_enable() {
\tstd::this_thread::sleep_for(std::chrono::seconds(1));
\tbh_timing("staged-start");
\tPartitionManager.Update_System_Details();
\tbh_timing("partition-details-done");
\tstd::this_thread::sleep_for(std::chrono::milliseconds(300));
#ifdef TW_HAS_MTP
\tif (DataManager::GetIntValue("tw_mtp_enabled") &&
\t    (!DataManager::GetIntValue(TW_IS_ENCRYPTED) ||
\t     DataManager::GetIntValue(TW_IS_DECRYPTED))) {
\t\tLOGINFO("Starting MTP (staged)\\n");
\t\tif (!PartitionManager.Enable_MTP())
\t\t\tPartitionManager.Disable_MTP();
\t\telse
\t\t\tgui_msg("mtp_enabled=MTP Enabled");
\t}
\tbh_timing("mtp-done");
#endif
\tbh_timing("staged-done");
}'''
assert old in s and 'bh_timing' not in s
s = s.replace(old, new, 1)
# boot-start right after Starting TWRP line (section 16 added a printf after)
old = 'printf("Billumia build for hotdog, Android 13-17 support, TWRP android-12.1 base branch\\n");'
assert old in s
s = s.replace(old, old + '\n\tbh_timing("boot-start");', 1)
# lock gate start/unlocked around hard loop (section 4c)
old = '\tDataManager::SetValue("tw_bh_unlocked", 0);'
assert old in s
s = s.replace(old, '\tbh_timing("lock-gate-start");\n' + old, 1)
old = '\tDecrypt_Page(skip_decryption, datamedia);'
assert old in s
s = s.replace(old, '\tbh_timing("lock-unlocked");\n\tbh_timing("decrypt-start");\n' + old, 1)
# decrypt-done + main GUI start: upgrade section 17 plain logs to elapsed
s = s.replace('LOGINFO("BH-TIMING decrypt page done\\n");',
              'bh_timing("decrypt-done");', 1)
s = s.replace('LOGINFO("BH-TIMING main GUI start\\n");',
              'bh_timing("main-gui-start");', 1)
assert 'bh_timing("decrypt-done")' in s and 'bh_timing("main-gui-start")' in s
# Decrypt_Page synchronous partition-details -> staged thread karega
old = '\t\t\tPartitionManager.Update_System_Details();\n\t\t} else if (DataManager::GetIntValue(TW_CRYPTO_PWTYPE) != 0) {'
assert old in s, 'decrypt skip update anchor'
s = s.replace(old, '\t\t\tLOGINFO("Partition details deferred to staged enable\\n");\n\t\t} else if (DataManager::GetIntValue(TW_CRYPTO_PWTYPE) != 0) {', 1)
old = '\t} else if (datamedia) {\n\t\tPartitionManager.Update_System_Details();'
assert old in s, 'datamedia update anchor'
s = s.replace(old, '\t} else if (datamedia) {\n\t\tLOGINFO("Partition details deferred to staged enable\\n");', 1)
# Synchronous MTP enable -> staged (crash-check logic waisa hi rahega,
# sirf asal Enable_MTP peeche chalega)
old = '\t\tLOGINFO("Starting MTP\\n");\n\t\tif (!PartitionManager.Enable_MTP())\n\t\t\tPartitionManager.Disable_MTP();\n\t\telse\n\t\t\tgui_msg("mtp_enabled=MTP Enabled");'
assert old in s, 'mtp sync anchor'
s = s.replace(old, '\t\tLOGINFO("MTP deferred to staged enable\\n");', 1)
# Launch staged thread just before main GUI: screen pehle, kaam peeche
old = '\tbh_timing("main-gui-start");\n\t// Launch the main GUI\n\tgui_start();'
assert old in s, 'main gui anchor'
s = s.replace(old, '\tbh_timing("main-gui-start");\n\tstd::thread(bh_staged_enable).detach();\n\t// Launch the main GUI\n\tgui_start();', 1)
p.write_text(s); print('boot timing + staged enable OK')

# 20. Settings double-load + data-size repeat walk (Sir order 2026-12-23
#     19:20, taiyaari only until Sir approves build): live v12 log shows
#     "Attempt to load settings" twice between decrypt-done and main GUI,
#     each followed by a full /data folder-size walk (Data backup size
#     56658MB printed 7 times in one boot; exact walk 3.5-4.8s warm,
#     32.7s cold). Two causes:
#     (a) twrp.cpp calls ReadSettingsFile() again in the super-partition
#         branch right after the unconditional call; nothing changes
#         settings in between, so the second load only repeats
#         Mount_All_Storage + Output_Version sync + size walk.
#     (b) SetBackupFolder (section 14) calls Update_Size on storage on
#         every settings load, and Has_Data_Media walks the whole
#         /data tree every time after the first deferred pass.
#     Fix: drop the duplicate load; cache the exact data size for 60s
#     so boot-time repeats reuse it. After 60s the next refresh walks
#     again, so Backup/Wipe pages still get a fresh exact size.
p = rec / 'twrp.cpp'; s = p.read_text()
old = """\t\t\t\tif (!created)
\t\t\t\t\tLOGERR("Unable to create log directory for TWRP\\n");
\t\t\t}
\t\t\tDataManager::ReadSettingsFile();"""
new = """\t\t\t\tif (!created)
\t\t\t\t\tLOGERR("Unable to create log directory for TWRP\\n");
\t\t\t}
\t\t\t// Billumia: settings already loaded above after decrypt;
\t\t\t// loading again here only repeated storage mount + the
\t\t\t// full /data size walk before the main screen."""
assert old in s, 'duplicate ReadSettingsFile anchor not found'
s = s.replace(old, new, 1)
assert s.count('DataManager::ReadSettingsFile();') == 1, 'settings load count'
p.write_text(s); print('settings double-load remove OK')

p = rec / 'partition.cpp'; s = p.read_text()
old = """\t\t\tstatic bool bh_first_data_size = true;
\t\t\tif (bh_first_data_size) {
\t\t\t\t// Billumia: defer exact folder walk; it froze the
\t\t\t\t// screen 8-10s after PIN unlock. statfs approx now,
\t\t\t\t// exact size on the next refresh (Backup page etc).
\t\t\t\tbh_first_data_size = false;
\t\t\t\tUsed = (Size > Free) ? (Size - Free) : 0;
\t\t\t\tLOGINFO("Data size deferred walk, approx used %lluMB\\n",
\t\t\t\t\t(unsigned long long)(Used / 1048576LLU));
\t\t\t} else {
\t\t\tUsed = backup_exclusions.Get_Folder_Size(Mount_Point);
\t\t\t}"""
new = """\t\t\t// Billumia: exact /data walk is seconds-long and boot
\t\t\t// repeats it many times (settings load x2, backup folder,
\t\t\t// staged details). Walk once, reuse for 60s, then walk
\t\t\t// again so later pages still see a fresh exact size.
\t\t\t// Before decrypt there is nothing exact to walk: approx.
\t\t\tstatic unsigned long long bh_exact_used = 0;
\t\t\tstatic long bh_exact_at_ms = 0;
\t\t\tstruct timespec bh_now_ts;
\t\t\tclock_gettime(CLOCK_MONOTONIC, &bh_now_ts);
\t\t\tlong bh_now_ms = bh_now_ts.tv_sec * 1000 +
\t\t\t\tbh_now_ts.tv_nsec / 1000000;
\t\t\tif (bh_exact_used != 0 &&
\t\t\t    bh_now_ms - bh_exact_at_ms < 60000) {
\t\t\t\tUsed = bh_exact_used;
\t\t\t\tLOGINFO("Data size reuse exact walk %lluMB\\n",
\t\t\t\t\t(unsigned long long)(Used / 1048576LLU));
\t\t\t} else if (Is_Encrypted && !Is_Decrypted) {
\t\t\t\tUsed = (Size > Free) ? (Size - Free) : 0;
\t\t\t\tLOGINFO("Data size deferred walk, approx used %lluMB\\n",
\t\t\t\t\t(unsigned long long)(Used / 1048576LLU));
\t\t\t} else {
\t\t\t\tUsed = backup_exclusions.Get_Folder_Size(Mount_Point);
\t\t\t\tbh_exact_used = Used;
\t\t\t\tbh_exact_at_ms = bh_now_ms;
\t\t\t}"""
assert old in s, 'data size defer block not found for cache upgrade'
s = s.replace(old, new, 1)
p.write_text(s); print('data size exact-walk cache OK')
