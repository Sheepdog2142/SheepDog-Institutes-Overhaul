"""SDI Space Program Projects generator.

Writes, under GameData/S-D-I-Overhaul/TechTree/:
  zzSpaceProgramLines/SpaceProgramProjects_Nodes.cfg  - the optional NATO / Eastern Bloc project + program nodes
  zzSpaceProgramLines/SpaceProgramProjects_Shift.cfg  - main-tree position edits that open room for the projects
  a "Space Program Projects" section at the end of each mod's own cfg (BDB_*_Tech.cfg, KODSTech.cfg, ...)
      - which replica part goes into which project; the part -> cfg map is parthomes.json (2026-12-09;
        this replaced the old single SpaceProgramProjects_Parts.cfg, which the generator now deletes)

usage:  python gen_projects.py [zzSpaceProgramLines folder]
        (default: the repo's GameData/S-D-I-Overhaul/TechTree/zzSpaceProgramLines next to this Tools folder; the mod
         cfgs are written in its parent TechTree folder. Copy the changed files into your KSP GameData afterwards.)

Needs:
  - KSP GameData (env SDI_GAMEDATA, default the Steam path) - the main tree is rebuilt from its config files
    WITHOUT this generator's own output, so re-running never shifts the tree twice.
  - The SDI Tech Tree Viewer folder (env SDI_VIEWER_DIR, default ~/SDI-TechTreeViewer) for its config parser,
    localization lookup and base_parts.json (the part list from the last game launch; build the viewer once
    after a launch to refresh it).
  - lineparts.json (frozen 2026-12-06 snapshot of BDB / Tantares / Tantares LV parts with their folder and
    original node cost - used for era sorting) and newparts.json (older raw scan of the newer replica mods)
    next to this script. New BDB/Tantares parts added by mod updates are NOT in lineparts.json.
"""
import json, re, sys, collections, os

HERE = os.path.dirname(os.path.abspath(__file__))
VIEWER = os.environ.get('SDI_VIEWER_DIR', os.path.join(os.path.expanduser('~'), 'SDI-TechTreeViewer'))
OUTDIR = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(
    os.path.join(HERE, '..', '..', 'GameData', 'S-D-I-Overhaul', 'TechTree', 'zzSpaceProgramLines'))
# per-node project icons (icons/projects/<node id>.png); a node without one falls back to the stock/rp0 icon below
PROJICONS = os.path.normpath(os.path.join(HERE, '..', '..', 'GameData', 'S-D-I-Overhaul', 'icons', 'projects'))
# stock icon used when a node has no project icon and the table below names an rp0_/cwp_ icon (those are not shipped)
STOCKICON = {'LV': 'RDicon_rocketry-general', 'PRG': 'RDicon_rocketry-veryHeavy', 'SC': 'RDicon_commandmodules',
             'HW': 'RDicon_construction-general', 'PHW': 'RDicon_construction-advanced', 'ST': 'RDicon_construction-specialized'}
_BASE = os.path.join(VIEWER, 'base_parts.json')
R = json.load(open(os.path.join(HERE, 'lineparts.json'), encoding='utf-8'))
# BDB / Tantares parts missing from the frozen lineparts.json snapshot can be listed here; their data is then
# read from the last launch's part list. (Empty: mira_crew_s1_1 was checked 2026-12-09 and is a part
# Tantares itself hides - TechHidden, category none - so it stays out of the projects.)
LINE_EXTRA = set()
_have_r = {p['name'] for p in R}
for _bp in json.load(open(os.path.join(os.environ.get('SDI_VIEWER_DIR', os.path.join(os.path.expanduser('~'), 'SDI-TechTreeViewer')),
                                       'base_parts.json'), encoding='utf-8'))['parts']:
    _v = {}
    for _k, _x in _bp['values']: _v.setdefault(_k, _x)
    if _v.get('name') in LINE_EXTRA and _v['name'] not in _have_r:
        _u = _bp['url'].split('/')
        R.append({'mod': _u[0], 'folder': _u[2] if len(_u) > 3 else '', 'sub': '', 'name': _v['name'],
                  'title': _v.get('title') or _v['name'], 'cat': _v.get('category', 'none'),
                  'crew': float(_v.get('CrewCapacity', 0) or 0), 'eng': any(m.startswith('ModuleEngines') for m in _bp['mods']),
                  'cost': float(_v.get('cost', 0) or 0), 'tech': _v.get('TechRequired', ''), 'url': _bp['url'], 'res': _bp['res']})
# which parts have an engine module (from the last launch's part list)
ENGS = {}
for _bp in json.load(open(_BASE, encoding='utf-8'))['parts']:
    _n = next((x for k, x in _bp['values'] if k == 'name'), None)
    if _n: ENGS[_n] = [1] if any(m.startswith('ModuleEngines') for m in _bp['mods']) else []
COLS = [10, 20, 45, 90, 160, 300, 550, 1000, 1500]
# Lines run LEFT from basicRocketryEnhancements (-2209,1635): cost rises right-to-left.
X = {c: -2385 - 175 * i for i, c in enumerate([10, 20, 45, 90, 160, 300, 550, 1000, 1500])}
ROWS = ['Eng', 'Tank', 'Struct', 'Crew', 'Sys']
ROWNAME = {'Eng': 'Engines', 'Tank': 'Tanks', 'Struct': 'Structures', 'Crew': 'Command & Crew', 'Sys': 'Spacecraft Systems'}
ROWDESC = {'Eng': 'rocket engines and motors', 'Tank': 'propellant tanks', 'Struct': 'adapters, interstages, decouplers, engine mounts and fairings',
           'Crew': 'crew capsules, crew modules and launch escape systems', 'Sys': 'avionics, RCS, power, communications, docking and thermal hardware'}
Y = {('US', r): 1635 + 60 * i for i, r in enumerate(ROWS)}
Y.update({('SU', r): 1960 + 60 * i for i, r in enumerate(ROWS)})
ERA = {'US': {10: 'Redstone & Vanguard', 20: 'Thor, Atlas & Mercury', 45: 'Titan II, Agena & Gemini', 90: 'Centaur, Titan III, Delta & MOL',
              160: 'Saturn I & Apollo', 300: 'Saturn IB, Lunar Module & Pegasus', 550: 'Saturn V, Skylab, Titan LDC, Taurus & Minotaur',
              1000: 'Shuttle, Titan IV, Delta II-IV, Atlas II-V & Falcon', 1500: 'Saturn II & MLV, SLS, Starship & NewSpace',
              2250: 'Starship Block 3'},
       'SU': {10: 'R-7 Semyorka', 20: 'Vostok & Kosmos', 45: 'Soyuz & Tsyklon', 90: 'Blok D & Briz', 160: 'Proton & Lunar Soyuz',
              300: 'LK Lander', 550: 'N1 & Salyut', 1000: 'Zenit, Energia, Mir & Zhuque-2', 1500: 'Zhuque-3 & Mars Expedition',
              2250: 'Mars Expedition'}}
NAT = {'US': 'NATO', 'SU': 'Eastern Bloc'}
I = 'S-D-I-Overhaul/icons/'
TANKICON = {10: I + 'SDItank', 20: I + 'SDItank', 45: I + 'SDItank', 90: 'RDicon_fuelSystems', 160: 'RDicon_fuelSystems-advanced',
            300: 'RDicon_largeVolumeContainment', 550: 'RDicon_fuelSystems-highPerformance', 1000: 'CommunityTechTree/UI/ctt_icon_specializedFuelStorage',
            1500: 'CommunityTechTree/UI/ctt_icon_exoticFuelStorage'}
STRICON = {10: 'RDicon_construction-general', 20: 'RDicon_construction-general', 45: I + 'rp0_icon_agena', 90: 'RDicon_construction-advanced',
           160: 'RDicon_automation', 300: 'RDicon_metalworks-advanced', 550: I + 'rp0_icon_gridfins', 1000: 'CommunityTechTree/UI/ctt_icon_exoticAlloys',
           1500: 'CommunityTechTree/UI/ctt_icon_exoticAlloys', 2250: 'CommunityTechTree/UI/ctt_icon_exoticAlloys'}
SYSICON = {10: 'RDicon_electrics', 20: 'RDicon_electrics', 45: I + 'rp0_icon_rcs', 90: 'RDicon_electrics-advanced', 160: 'RDicon_electrics-large',
           300: 'RDicon_electrics-specialized', 550: 'RDicon_electrics-experimental', 1000: 'CommunityTechTree/UI/ctt_icon_highTechElectricalSystems',
           1500: 'CommunityTechTree/UI/ctt_icon_highTechElectricalSystems'}
ICON = {
    ('US', 'Eng'): {10: I + 'cwp_icon_V2', 20: I + 'rp0_icon_LR89', 45: I + 'rp0_icon_LR87', 90: I + 'rp0_icon_RL10', 160: I + 'rp0_icon_H1',
                    300: I + 'rp0_icon_J2', 550: I + 'rp0_icon_F1', 1000: I + 'rp0_icon_RS68', 1500: I + 'rp0_icon_raptor'},
    ('SU', 'Eng'): {10: I + 'rp0_icon_RD107', 20: 'RDicon_rocketry-general', 45: I + 'rp0_icon_RD0110', 90: 'RDicon_rocketry-heavy',
                    160: I + 'rp0_icon_RD0212', 300: 'RDicon_rocketry-heavier', 550: I + 'rp0_icon_NK33', 1000: I + 'rp0_icon_RD170', 1500: I + 'rp0_icon_RD0410'},
    ('US', 'Crew'): {10: I + 'rp0_icon_mercury', 20: I + 'rp0_icon_mercury', 45: I + 'rp0_icon_gemini', 90: I + 'rp0_icon_geminiAgena', 160: I + 'rp0_icon_apollo',
                     300: I + 'rp0_icon_lem', 550: I + 'rp0_icon_skylab', 1000: I + 'rp0_icon_shuttle', 1500: I + 'rp0_icon_dragon'},
    ('SU', 'Crew'): {10: I + 'rp0_icon_reentry', 20: I + 'rp0_icon_reentry', 45: I + 'rp0_icon_soyuz7k', 90: I + 'rp0_icon_soyuz7k', 160: I + 'rp0_icon_lunarReentry',
                     300: I + 'cwp_icon_LK', 550: I + 'rp0_icon_salyut1', 1000: I + 'rp0_icon_mir', 1500: I + 'rp0_icon_tks'},
}
for n in ('US', 'SU'):
    ICON[(n, 'Tank')] = TANKICON; ICON[(n, 'Struct')] = STRICON; ICON[(n, 'Sys')] = SYSICON
ICON[('US', 'Sys')] = {**SYSICON, 550: I + 'rp0_icon_skylab'}
ICON[('SU', 'Sys')] = {**SYSICON, 550: I + 'rp0_icon_tks'}

KEEPCAT = {'Science', 'Cargo', 'Ground', 'Robotics', 'none', '-1', None, ''}


def snap(c):
    if c <= 10: return 10
    if c <= 20: return 20
    return min(COLS, key=lambda k: abs(k - c))


def short(n):
    return re.sub(r'^(bluedog|BDB)_', '', n, flags=re.I)


# ---------------- US (BDB) era rules ----------------
US_SKIP_FOLDERS = {'Shared', 'ProbeExpansion', 'X15', 'Science', 'LaunchClamps', 'ConformalDecals', 'Hexagon', ''}
US_SKIP_RE = r'^(Corona|Keyhole|Oscar|Strawman|Agena_Subsat|Pegasus_(ElectronicsCanister|ElectronSpectrometer|ForwardSolar|MM_Experiment|Solar|Truss)$)'


def us_era(f, n, c):
    s = short(n)
    if re.match(US_SKIP_RE, s): return None
    if f == 'Saturn':
        if re.match(r'(Saturn_)?(Pegasus)', s): return None
        if re.search(r'S1E|S4F|LRB|M1_mount|Radiator|SNAP29|S1D|AJ260|J2T|S4C|4p25m|5m_adapter|6p25m', s): return 1000
        if re.search(r'S1C|S2_|S2$|_s2_|Engine_F1', s): return 550
        if re.search(r'S1B|S4B|S4b|Engine_J2$|SideDocking', s): return 300
        if re.search(r'S1_|S4_|Engine_H1', s): return 160
        return snap(c)
    if f == 'Atlas':
        if 'CELV' in s: return 300
        if re.search(r'SLV3X|tricoupler|castor4a|OV1|J1U|conicalAdapter|1p25m_structuralAdapter', s): return 90
        return 20
    if f == 'AtlasV': return 1000
    if f == 'Centaur':
        if s.startswith('CentaurT'): return 300
        if re.match(r'CentaurD|centaur1875|Centaur_MPF', s): return 90
        return 1000
    if f == 'Delta':
        if re.search(r'DeltaIV|Delta4|DCSS|GEM60|RS68', s): return 1000
        return 90
    if f == 'Titan':
        if re.search(r'Titan4|SRMU', s): return 300
        if re.search(r'LR87_LH2|SOLTAN|UA120|Titan3|Transtage|Titan23G|IDCSP|SRB_Parachute|Titan_S2_Tank', s): return 90
        return 45
    if f == 'LDC': return 300
    if f == 'Agena':
        if 'SOT' in s: return 300
        if re.match(r'Agena(B|D)?_FairingBase|Agena_Decoupler_LunarOrbiter|AgenaD', s): return 45
        return 45
    if f in ('Able', 'Thor', 'Vega'): return 20
    if f in ('Redstone', 'Vanguard'): return 10
    if f == 'Jupiter': return 20 if s.startswith('Juno4') else 10
    if f == 'Mercury': return 20
    if f == 'Gemini':
        if s.startswith('BigG'): return 550
        if s.startswith('GeminiB'): return 90
        if re.search(r'Lander|LunarRecon|LongFerry|Augustus|ArrowSM', s): return 160
        return 45
    if f == 'MOL': return 90
    if f == 'Apollo':
        if re.search(r'AARDV|ASTP|APAS', s): return 550
        if re.match(r'(LM_|LRV|LTV|EarlyLunarShelter)', s): return 300
        return 160
    if f == 'Skylab':
        if s.lower().startswith('spacelab'): return 1000
        return 550
    if f == 'APAS': return 550
    if f == 'Timberwind': return 1000
    if f == 'Engines':
        if re.search(r'MB60|XLR129', s): return 1000
        if re.search(r'NERVA|smallNuclear|RL20|RS30', s): return 300
        return 20
    if f == 'Solids':
        if s.startswith('Scout') or re.search(r'Castor2$|Castor_Radial|UpperSolids_(BE3|Altair)', s): return 20
        if re.match(r'(Minuteman|Minotaur|Burner2)', s): return 45
        if re.match(r'(IUS|TOS)', s): return 300
        return 90
    if f == 'SAF_Fairings':
        for pat, era in [(r'^(Ablestar|Delta2_1875)', 20), (r'^(AgenaD?_|Agena_Titan|Agena_POPPY)', 45), (r'^(Athena|Delta2_metal|Titan3)', 90),
                         (r'^(AtlasV|Centaur_FairingBase4xx|DCSS|DeltaIV)', 1000), (r'^(Juno|Vanguard)', 10), (r'^Saturn_S4B', 300),
                         (r'^Skylab', 550), (r'^spacelab', 1000), (r'^Titan4', 300)]:
            if re.search(pat, s): return era
        if re.match(r'(Hexagon|Strawman)', s): return None
        return snap(c)
    if f == 'Generic':
        if 'SII_SLA' in s: return 550
        if 'h03_SLA' in s: return 300
        return snap(c)
    if f == 'Solids': return snap(c)
    return 'UNMAPPED'


# ---------------- Soviet (Tantares) era rules ----------------
SU_FOLDER = {'core_vostok': 20, 'core_soyuz_v2': 45, 'core_lok': 160, 'core_lk_1': 300, 'core_lk_700': 300, 'core_lk_v2': 300,
             'core_salyut': 550, 'core_almaz': 550, 'core_va_v2': 550, 'core_fgb': 550, 'core_progress': 550,
             'core_mir': 1000, 'core_mir_37k': 1000, 'core_pirs_v2': 1000, 'core_rassvet': 1000, 'core_sofora': 1000, 'core_polyus': 1000,
             'core_fgb_tug': 1000, 'core_mek_fgb': 1500, 'core_mek_mav': 1500, 'core_mek_mok': 1500, 'core_nep': 1500,
             'BLOK_E': 20, 'KOSMOS': 20, 'KOSMOS_2I': 20, 'CORE_BLOK_D_V2': 90, 'BRIZ': 90, 'FREGAT': 90, 'CORE_PROTON_V2': 160, 'PROTON': 160}


def su_era(f, n, c):
    if f in ('core_meteor',): return None
    if f in SU_FOLDER: return SU_FOLDER[f]
    if f == 'SOYUZ':
        if re.search(r'engine_s1_3|engine_s1p5_3', n): return 45
        return 10
    if f == 'SOYUZ_V2': return 45
    if f in ('ANY_ENGINE', 'ANY_FUEL_TANK', 'ANY_STRUCTURAL', 'ANY_FAIRING', 'ANY_GRID_FIN', 'ANY_RCS'):
        rules = [(r'^libra_lv', 550), (r'rd_0110', 45), (r'rd_0120|rd_0122|rd_170|rd_120_|rd_8_|^hydra_lv|^rotanev_lv', 1000),
                 (r'rd_253|rd_0210|rd_0213|rd_0214', 160), (r'rd_58_|^tantares_us_|^blok_d_v2', 90),
                 (r'rd_250|rd_252|rd_855|rd_856|^berehynia', 45)]
        for pat, era in rules:
            if re.search(pat, n): return era
        return 'UNMAPPED'
    if f in ('ANY', 'ANY_TRUSS_DECOUPLER') or f.startswith('any_') or f in ('misc_endcaps', 'misc_fairings'):
        return snap(c)
    return 'UNMAPPED'


WHEEL_RE = re.compile(r'wheel|rover|LRV|track|ski\b|Landing Ski', re.I)


def keep_out(p):
    """Parts that stay in their current (main-tree) node."""
    c = p['cat']
    if c == 'Science' and float(p.get('crew') or 0) > 0: return False   # crewed lab modules count as crew
    if c == 'Ground': return bool(WHEEL_RE.search((p.get('title') or '') + ' ' + p['name']))  # landing legs move, wheels/skis stay
    return c in KEEPCAT


def row(p):
    c = p['cat']; t = (p['title'] or '') + ' ' + p['name']
    if keep_out(p): return None
    if c == 'Ground': return 'Sys'   # landing legs belong to the spacecraft / program they land
    if re.search(r'\bLES\b|Escape|_LES|LAS\b', t): return 'Crew'
    if ENGS.get(p['name']) and c in ('Engine', 'Propulsion'): return 'Eng'
    if c == 'FuelTank' or c == 'Propulsion': return 'Tank'
    if c in ('Coupling', 'Structural', 'Aero', 'Payload'): return 'Struct'
    if p['crew'] > 0: return 'Crew'
    return 'Sys'


# ---------------- space stations (own "Station" project type, row 'Stn') ----------------
# Tantares station families: these folders, plus any shared-folder part whose name starts with the same
# family prefix (e.g. Mir's "eridani" solar arrays live in any_solar).
TANT_STATION = {'core_almaz', 'core_salyut', 'core_fgb', 'core_mir', 'core_mir_37k', 'core_pirs', 'core_pirs_v2',
                'core_rassvet', 'core_sofora', 'core_polyus', 'core_mek_mok'}
def fam(n):
    """Tantares family prefix; the Mars expedition ('mek_') is split per vehicle (mek_mok = orbital complex)."""
    a = n.lower().split('_')
    return '_'.join(a[:2]) if a[0] == 'mek' else a[0]


# Tantares spacecraft families whose own tanks/engines must sit with their launcher's project
SC_LAUNCHER_ERA = {'andromeda': 20,   # Vostok spacecraft  -> Project Vostok
                   'lk': 300}         # LK lunar lander    -> Project L3 (N1-L3 complex)
# ...and whose own equipment (legs, avionics) belongs to that spacecraft's era
SC_OWN_ERA = {'andromeda': 20, 'lk': 300, 'mek_mpk': 1500}

STN_PREFIX = collections.Counter()
for p in R:
    if p['mod'] == 'Tantares' and p['folder'] in TANT_STATION:
        STN_PREFIX[(fam(p['name']), SU_FOLDER.get(p['folder']) or 1000)] += 1
STN_PREFIX_ERA = {}
for (pre, era), n in STN_PREFIX.most_common():
    STN_PREFIX_ERA.setdefault(pre, era)


def station_era(p, era):
    """Return the station era if this part belongs to a space station, else None."""
    m, f, n, t = p['mod'], p.get('folder') or '', p['name'], p.get('title') or ''
    if m == 'Bluedog_DB':
        if re.search(r'Spacelab', n, re.I): return 1000
        if re.search(r'Tianja', n, re.I): return 1000
        if f == 'MOL': return 90
        if f == 'Skylab': return 550
        if f == 'Gemini' and re.search(r'Station|LMSS|InflatableAirlock', n + ' ' + t, re.I): return 90
    if m == 'Tantares':
        if f in TANT_STATION: return SU_FOLDER.get(f, era)
        if f.startswith('any_'):
            pre = fam(n)
            if pre in STN_PREFIX_ERA: return STN_PREFIX_ERA[pre]
    if m == 'TundraTechnologies' and n.startswith('TT_G1'): return 1500      # Gaira = Haven-1 commercial station
    return None


assign = collections.defaultdict(list)  # (nat,row,era) -> [(mod,name,title)]
unm, skipped = [], collections.Counter()
for p in R:
    if keep_out(p): skipped['keep-category'] += 1; continue
    if p['mod'] == 'Bluedog_DB':
        if p['folder'] in US_SKIP_FOLDERS: skipped['bdb-' + (p['folder'] or 'root')] += 1; continue
        era, nat = us_era(p['folder'], p['name'], p['cost']), 'US'
        if re.match(r'(bluedog|BDB)_Shuguang', p['name'], re.I): era, nat = 45, 'SU'
        if re.match(r'(bluedog|BDB)_Tianja', p['name'], re.I): era, nat = 1000, 'SU'
    else:
        era, nat = su_era(p['folder'], p['name'], p['cost']), 'SU'
    se = station_era(p, era)
    if se:
        assign[(nat, 'Stn', se)].append((p['mod'], p['name'], p['title'] or p['name'])); continue
    if era is None: skipped['skip-rule'] += 1; continue
    if era == 'UNMAPPED': unm.append((p['mod'], p['folder'], p['name'])); continue
    r = row(p)
    if r is None: continue
    # Advanced Gemini (lunar lander stages, Arrow / Long Ferry / Lunar Recon service modules): spacecraft
    # hardware, so the era spacecraft node instead of the launch vehicle node (2026-12-08)
    if p['mod'] == 'Bluedog_DB' and p['folder'] == 'Gemini' and era == 160 and r in ('Eng', 'Tank'): r = 'Sys'
    # spacecraft tanks/propulsion go with the launch vehicle that flew the spacecraft
    if p['mod'] == 'Tantares' and r in ('Eng', 'Tank') and fam(p['name']) in SC_LAUNCHER_ERA:
        era = SC_LAUNCHER_ERA[fam(p['name'])]
    # spacecraft equipment from Tantares' shared folders (legs etc.) goes to its own spacecraft's project
    if p['mod'] == 'Tantares' and r in ('Sys', 'Crew') and fam(p['name']) in SC_OWN_ERA:
        era = SC_OWN_ERA[fam(p['name'])]
    assign[(nat, r, era)].append((p['mod'], p['name'], p['title'] or p['name']))

# ---------------- newer replica mods ----------------
# Read from the last launch's ModuleManager cache (via the tech tree viewer's base_parts.json) so
# newly added/updated parts are never missed; fall back to the older raw-file scan for anything else.
NEWMODS = {'Cormorant Aeronology', 'TundraExploration', 'TundraTechnologies', 'KODS', 'Benjee10_Orion',
           'StarshipExpansionProject', 'KerbalReusabilityExpansion'}
NEW = json.load(open(os.path.join(HERE, 'newparts.json'), encoding='utf-8'))
_seen = {p['name'] for p in NEW}
if os.path.exists(_BASE):
    for bp in json.load(open(_BASE, encoding='utf-8'))['parts']:
        url = bp['url'] or ''
        mod = url.split('/')[0]
        if mod not in NEWMODS: continue
        v = {}
        for k, x in bp['values']: v.setdefault(k, x)
        if not v.get('name') or v['name'] in _seen: continue
        if (v.get('TechHidden') or '').lower() == 'true': continue
        _seen.add(v['name'])
        eng = any(mm.startswith('ModuleEngines') for mm in bp['mods'])
        try: crew = float((v.get('CrewCapacity') or '0').split()[0])
        except ValueError: crew = 0
        NEW.append(dict(mod=mod, rel=url[len(mod) + 1:], name=v['name'], title=v.get('title'), cat=v.get('category'),
                        crew=crew, thrust=1 if eng else 0, cached=True))


def new_era(p):
    m, rel = p['mod'], p['rel']
    if m == 'Cormorant Aeronology':
        if rel.startswith('Assets/shuttleStack'): return 'US', 1000
        if rel.startswith('Assets/engines') and (p['thrust'] or 0) >= 500: return 'US', 1000  # ST-25 (SSME); OMS stays with orbiter
        return None
    if m == 'TundraExploration':
        if '/FALCON_CLAMP' in '/' + rel: return None
        if 'RodanV2' in rel: return 'US', 1500
        return 'US', 1000
    if m == 'KODS':
        if 'Parts/Zhuque3' in rel: return 'SU', 1500
        if 'Parts/Zhuque/' in rel: return 'SU', 1000
        if re.search(r'Parts/(Astra|Electron)/', rel): return 'US', 1000
        return 'US', 1500
    if m in ('Benjee10_Orion', 'StarshipExpansionProject'): return 'US', 1500
    if m == 'KerbalReusabilityExpansion':
        if re.match(r'(Engine|FuelTank|HeatShield)/', rel): return 'US', 1500
        return 'US', 1000
    if m == 'TundraTechnologies' and p['name'].startswith('TT_G1'): return 'US', 1500
    return None
for p in NEW:
    if not p['name']: continue
    q = dict(mod=p['mod'], name=p['name'], title=p['title'], cat=p['cat'], crew=float(p['crew'] or 0))
    if keep_out(q): continue
    if p['mod'] == 'Cormorant Aeronology' and p.get('cached'): continue   # needs real thrust; raw scan covers it
    ne = new_era(p)
    if not ne: skipped['new-stays'] += 1; continue
    nat, era = ne
    ENGS[p['name']] = [1] if p['thrust'] else []
    se = station_era(q, era)
    if se:
        assign[(nat, 'Stn', se)].append((p['mod'], p['name'], p['title'] or p['name'])); continue
    r = row(q)
    if r is None: continue
    assign[(nat, r, era)].append((p['mod'], p['name'], p['title'] or p['name']))

if unm:
    print('UNMAPPED', len(unm)); [print(' ', u) for u in unm[:60]]

# =====================================================================================
#  PROJECTS: optional NATO / Eastern Bloc nodes hanging off the matching main-tree nodes
# =====================================================================================
sys.path.insert(0, VIEWER)
import build_viewer as bv
from build_viewer import loc
SIDE = {'US': 'NATO', 'SU': 'EAST'}
MODNEEDS = {'Bluedog_DB': 'Bluedog_DB', 'Tantares': 'Tantares', 'TantaresLV': 'TantaresLV', 'KODS': 'KODS', 'Benjee10_Orion': 'Benjee10_Orion',
            'StarshipExpansionProject': 'StarshipExpansionProject', 'TundraExploration': 'TundraExploration',
            'KerbalReusabilityExpansion': 'KerbalReusabilityExpansion', 'Cormorant Aeronology': 'CormorantAeronology',
            'TundraTechnologies': 'TundraTechnologies', 'Benjee10_shuttleOrbiter': 'Benjee10_shuttleOrbiter',
            'MKShuttle': 'MKShuttle', 'ORANGES': 'ORANGES', 'PhotonCorp': 'PhotonCorp',
            'RocketMotorMenagerie': 'RocketMotorMenagerie', 'NearFutureLaunchVehicles': 'NearFutureLaunchVehicles'}
TYPES = {'LV': ('Eng', 'Tank'), 'SC': ('Crew', 'Sys'), 'HW': ('Struct',), 'ST': ('Stn',)}
TYPENAME = {'LV': 'launch vehicle', 'SC': 'spacecraft', 'HW': 'launch vehicle hardware', 'ST': 'space station',
            'PRG': 'modern rocket program', 'PHW': 'modern program hardware'}
TYPEDESC = {'LV': 'rocket engines and propellant tanks',
            'SC': 'crew capsules, crew/station modules, escape systems and spacecraft systems (avionics, RCS, power, docking)',
            'HW': 'adapters, interstages, decouplers, engine mounts, fins and fairings',
            'ST': 'space station modules, equipment and structure'}
GATE = {
    'LV': {10: ['basicRocketry', 'earlyTanks'], 20: ['generalRocketry', 'basicTanks'], 45: ['advRocketry', 'generalTanks'],
           90: ['heavyRocketry', 'fuelSystems'], 160: ['heavierRocketry', 'advFuelSystems'], 300: ['specializedrocketry', 'largeVolumeContainment'],
           550: ['veryHeavyRocketry', 'highPerformanceFuelSystems'], 1000: ['experimentalRocketry', 'specializedFuelStorage'],
           1500: ['giganticRocketry', 'exoticFuelStorage'],
           2250: ['colossalRocketry', 'extremeFuelStorage']},   # Colossal tier: program nodes only (Starship Block 3, MEK)
    'SC': {10: ['survivability'], 20: ['reentryPods1'], 45: ['enhancedSurvivability'], 90: ['simpleCommandModules'], 160: ['commandModules'],
           300: ['heavyCommandModules'], 550: ['specializedCommandModules'], 1000: ['cuttingEdgeCommandModules'], 1500: ['earlyCommandCenters']},
    'HW': {10: ['structures1'], 20: ['basicConstruction'], 45: ['generalConstruction'], 90: ['advConstruction'], 160: ['specializedConstruction'],
           300: ['advMetalworks'], 550: ['metaMaterials'], 1000: ['cuttingEdgeConstruction'], 1500: ['nearFutureConstruction'],
           2250: ['orbitalAssembly']},
    'ST': {90: ['recycling'], 160: ['hydroponics'], 300: ['earlyOrbitalModules'], 550: ['shortTermHabitation'],
           1000: ['longTermHabitation'], 1500: ['longTermHabitation']},
}
NAME = {
    ('US', 'LV'): {10: 'Project Redstone', 20: 'Project Atlas', 45: 'Project Titan', 90: 'Project Centaur', 160: 'Project Saturn I',
                   300: 'Project Saturn IB', 550: 'Project Saturn V', 1000: 'Shuttle & EELV Program', 1500: 'Project Artemis'},
    ('US', 'SC'): {10: 'Explorer Program', 20: 'Project Mercury', 45: 'Project Gemini', 90: 'Gemini B Program', 160: 'Apollo Program',
                   300: 'Apollo Lunar Module', 550: 'Apollo Applications Program', 1000: 'Shuttle & Commercial Crew', 1500: 'Artemis Program'},
    ('SU', 'LV'): {10: 'Project R-7', 20: 'Project Vostok', 45: 'Project Soyuz', 90: 'Project Blok D', 160: 'Project Proton',
                   300: 'Project L3', 550: 'Project N1', 1000: 'Project Energia', 1500: 'Mars Expedition (MEK)'},
    ('SU', 'SC'): {10: 'Sputnik Program', 20: 'Vostok Program', 45: 'Soyuz Program', 90: 'Zond Program', 160: 'Lunar Soyuz Program',
                   300: 'LK Lander Program', 550: 'Soyuz Ferry Program', 1000: 'Soyuz TM Program', 1500: 'Mars Expedition Spacecraft'},
    ('US', 'ST'): {90: 'Manned Orbiting Laboratory', 550: 'Skylab', 1000: 'Spacelab', 1500: 'Commercial Station (Haven)'},
    ('SU', 'ST'): {550: 'Salyut & Almaz', 1000: 'Mir & Tiangong', 1500: 'Mars Orbital Complex'},
}
HWBASE = {'US': {10: 'Redstone', 20: 'Atlas', 45: 'Titan', 90: 'Centaur', 160: 'Saturn I', 300: 'Saturn IB', 550: 'Saturn V',
                 1000: 'Shuttle, EELV & Falcon', 1500: 'SLS, Starship & NewSpace'},
          'SU': {10: 'R-7', 20: 'Vostok', 45: 'Soyuz', 90: 'Blok D', 160: 'Proton', 300: 'L3', 550: 'N1', 1000: 'Energia & Zhuque-2',
                 1500: 'Mars Expedition & Zhuque-3'}}
SIDEDESC = {'US': 'NATO (US, European and Japanese)', 'SU': 'Eastern Bloc (Soviet/Russian and Chinese)'}
STNICON = {('US', 90): I + 'rp0_icon_geminiAgena', ('US', 550): I + 'rp0_icon_skylab', ('US', 1000): I + 'rp0_icon_shuttle',
           ('US', 1500): 'RDicon_specializedConstruction', ('SU', 550): I + 'rp0_icon_salyut1', ('SU', 1000): I + 'rp0_icon_mir',
           ('SU', 1500): I + 'rp0_icon_tks'}
ICONS = {'LV': lambda nat, e: ICON[(nat, 'Eng')][e], 'SC': lambda nat, e: ICON[(nat, 'Crew')][e], 'HW': lambda nat, e: STRICON[e],
         'ST': lambda nat, e: STNICON.get((nat, e), 'RDicon_specializedConstruction')}


def read_core():
    """Main-tree nodes as the game builds them WITHOUT this generator's files (and without the viewer's
    zzzLayout edits), so positions are never shifted twice."""
    bv.MODS = bv.installed_mods()
    own = {'zzspaceprogramlines', 'zzzlayout'}
    skip = lambda f: bool(own & {part.lower() for part in os.path.normpath(f).split(os.sep)})
    tree, _ = bv.rebuild_tree([], exclude=skip)
    out = {}
    for rd in tree['nodes']:
        if rd['name'] != 'RDNode': continue
        dd = bv.rd_dict(rd)
        if not dd['id'] or dd['id'].startswith(('sdiUS_', 'sdiSU_', 'sdiNATO_', 'sdiEAST_')): continue
        out[dd['id']] = dict(title=loc(dd['t']), x=dd['x'], y=dd['y'], z=dd['z'])
    return out


CORE = read_core()
# safety net: the unshifted tree has earlyTanks at y 1470; anything else means our own Shift file leaked in
assert CORE['earlyTanks']['y'] < 1500, ('main tree already shifted - refusing to shift twice', CORE['earlyTanks'])
for tg in GATE.values():
    for gs in tg.values():
        for gid in gs: assert gid in CORE, gid

# Three horizontal gaps (old y thresholds). Every main-tree node at/above a threshold moves up.
BANDS = [(350, 80, 'space station projects, above the life support / habitation row'),
         (960, 80, 'spacecraft projects, above the command-module row'),
         (1440, 85, 'hardware projects, above the construction rows'),
         (1500, 75, 'launch vehicle projects, between the fuel tank row and the rocketry row')]


def shifted(y): return y + sum(s for th, s, _ in BANDS if y >= th)


COLX = {10: -2209, 20: -2065, 45: -1926, 90: -1723, 160: -1519, 300: -1309, 550: -1118, 1000: -927, 1500: -736}
DX = {'US': -36, 'SU': 36}           # NATO left of the era column, Eastern Bloc right
PROJ_Y = {'ST': shifted(320) + 70, 'SC': shifted(930) + 70, 'HW': shifted(1412) + 70, 'LV': shifted(1470) + 75}
assert PROJ_Y['ST'] + 70 <= shifted(380) and PROJ_Y['SC'] + 70 <= shifted(990) and PROJ_Y['HW'] + 70 <= shifted(1470), PROJ_Y
assert PROJ_Y['LV'] + 70 <= shifted(1551), (PROJ_Y, shifted(1551))


def pid(nat, t, era): return f'sdi{SIDE[nat]}_{t}_{era}'


# Projects are optional side content behind their main-tree gate, so they cost less than it
# (like the cheaper "enhancement" nodes): rockets/programs, spacecraft and stations 50% of the era cost,
# hardware 25%.
COST_SHARE = {'LV': 0.5, 'PRG': 0.5, 'SC': 0.5, 'ST': 0.5, 'HW': 0.25, 'PHW': 0.25}


def proj_cost(p):
    return max(1, int(p['era'] * (p.get('share') or COST_SHARE[p['t']]) + 0.5))


# ---------------- modern rocket PROGRAMS (eras 1000 / 1500) ----------------
# In the Shuttle (1000) and Artemis (1500) brackets every rocket family gets its own node holding the
# whole program (engines, tanks, hardware, legs/fins and its own crew vehicle). They replace the generic
# era-1000/1500 launch-vehicle and hardware nodes. BDB/Tantares crew & systems of these eras stay in the
# era spacecraft nodes. Program nodes need the same main-tree gates as the era's launch vehicle project.
PROGRAMS = [  # (side, era, key, title, icon, description of what is inside)
    ('US', 1000, 'Shuttle', 'Space Shuttle', I + 'rp0_icon_shuttle',
     'the Space Shuttle launch stack: external tanks, solid and liquid boosters, main engines and recovery hardware (Cormorant Aeronology, the ORANGES STS external tank and Liquid Rocket Boosters, the PhotonCorp RSRB-4 booster, the Rocket Motor Menagerie RS-25 family, Mini Kerbal Shuttle stack)'),
    # Small solid launchers on the MODERN line (split 2026-12-08): Pegasus (1990) on Early Modern (300),
    # Taurus/Athena/Minotaur/Peacekeeper on Modern (550). Small, simple solid rockets from missile stages.
    ('US', 300, 'Pegasus', 'Pegasus', I + 'rp0_icon_RS68',
     'the air-launched Pegasus solid rocket with its HAPS upper stage: Orion 50/38 motors, wing, fins and fairing (BDB)'),
    ('US', 550, 'SmallSolid', 'Taurus, Athena & Minotaur', I + 'rp0_icon_RS68',
     'the 1980s-2000s solid-fuel launchers built from missile stages: Peacekeeper, Taurus, Athena and Minotaur I, with their avionics, interstages, fins and fairings (BDB)'),
    # Traditional heavy line (split 2026-12-08): the 1989-91 versions on Super Heavy (1000).
    ('US', 1000, 'EELV', 'Titan IV, Delta II & Atlas II/III', I + 'rp0_icon_LR87',
     'Titan IV (SRMU booster and fairings), Titan III Commercial fairings, Delta II and Delta III, the IUS upper stage, Atlas II/III (Bossart-ADLV balloon tanks, booster skirt and fins) and the other BDB rockets of the era'),
    # Delta IV & Atlas V: also on Super Heavy, but behind the Titan IV / Delta II / Atlas II program it
    # evolved from (its required parent), at a discount (2026-12-08)
    ('US', 1000, 'DeltaIV', 'Delta IV & Atlas V', I + 'rp0_icon_RS68',
     'Delta IV (RS-68 common booster cores, DCSS upper stage, Heavy decouplers) and Atlas V (RD-180 common core booster, solid boosters, Centaur III) with their adapters and fairings (BDB)'),
    # Titan LDC: 3.125m tanks only (runs on Titan engines). The concept dates from 1966 (LDC-2, Titan 3L2/3L4),
    # contemporary with Saturn V, so it sits on Very Heavy Rocketry (550) at a reduced cost
    # (Gigantic -> Super Heavy -> Very Heavy, 2026-12-08)
    ('US', 550, 'TitanLDC', 'Titan LDC', I + 'rp0_icon_LR87',
     'the unflown Titan Large Diameter Core (1966 LDC-2, Titan 3L2/3L4, and its late-1980s Barbarian revival): the wide Herakles first and second stage tanks, their avionics unit, engine mounts, interstage, adapters, nose cone and 3.5m fairing bases (BDB)'),
    ('US', 1000, 'Falcon', 'Falcon & Dragon', I + 'rp0_icon_falcon9',
     'SpaceX Falcon 1, Falcon 9 and Falcon Heavy with the Dragon spacecraft (Tundra Exploration), plus reusable-booster legs, grid fins and trunk (Kerbal Reusability Expansion)'),
    ('US', 1000, 'Electron', 'Electron & Astra', 'RDicon_rocketry-general',
     'Rocket Lab Electron, Astra and Helios small launchers (KODS)'),
    # Gigantic (1500) heavy line: the unflown heavy-lift studies plus SLS (merged / moved 2026-12-08)
    ('US', 1500, 'Saturn2', 'Saturn II & MLV', I + 'rp0_icon_J2',
     'the Saturn V successor studies. Saturn II (S-II based Saturns): the S-ID stage-and-a-half booster, S-IVC / S-IVF stages, the J-2T aerospike, cryogenic stage radiators, SNAP-29 power and wide Saturn adapters. Saturn MLV (Modified Launch Vehicle): Saturn V uprated with strap-on boosters - the AJ-260 based Sarnus-BR-425 solid booster, Sarnus LRB liquid boosters and the S-IE tank (BDB)'),
    ('US', 1500, 'Artemis', 'Project Artemis (SLS & Orion)', I + 'rp0_icon_orion',
     'the Space Launch System and Orion spacecraft (Artemis construction kit) and BDB rockets of the era'),
    ('US', 1500, 'Starship', 'Starship', I + 'rp0_icon_raptor',
     'early SpaceX Starship and Super Heavy: the suborbital hopper and prototype, Block 1 and Block 2 ships, the Block 1 booster and Raptor 1 and 2 engines (Starship Expansion Project)'),
    ('US', 2250, 'Starship3', 'Starship Block 3', I + 'rp0_icon_raptor',
     'the later SpaceX Starship: Block 3 ship and Super Heavy booster, Raptor 3 engines and docking hardware (Starship Expansion Project)'),
    ('US', 1500, 'NewSpace', 'Vulcan, Neutron & Terran', I + 'rp0_icon_atlas',
     'ULA Vulcan, Rocket Lab Neutron and Relativity Terran 1 (KODS)'),
    ('SU', 1000, 'Energia', 'Energia & Zenit', I + 'rp0_icon_RD170',
     'Energia, Zenit and other Soviet/Russian launchers of the era (Tantares LV, Tantares)'),
    ('SU', 1000, 'Zhuque2', 'Zhuque-2', I + 'rp0_icon_raptor',
     'LandSpace Zhuque-2 (KODS)'),
    ('SU', 1500, 'Zhuque3', 'Zhuque-3', I + 'rp0_icon_raptor',
     'LandSpace Zhuque-3 reusable launcher (KODS)'),
    ('SU', 2250, 'MEK', 'Mars Expedition (MEK)', ICON[('SU', 'Eng')][1500],
     'the Soviet Mars expedition complex launch and propulsion hardware (Tantares)'),
]
PROG_ERA = {(s, k): e for s, e, k, *_ in PROGRAMS}
# High-tech programs hang off the MODERN rocketry line (Experimental Modern / Cutting-Edge / Near Future)
# instead of the heavy line, still with the fuel-tank node of their tier (2026-12-08). The era keeps
# chronology: no modern rocket unlocks before much older designs.
# Tank balance (2026-12-09): the tank gate matches the program's widest tank, not its era, so the player
# doesn't have to research 7.5 m / 10 m tank nodes for 2-5 m rockets. The rocketry gate still sets the tier.
#   High Performance Fuel Systems (5 m): every program whose tanks are 5 m or smaller (Energia/Zenit are 5 m)
#   Specialized Fuel Storage (7.5 m):    Starship (widest tanks of any program)
HPF, SFS = 'highPerformanceFuelSystems', 'specializedFuelStorage'
PROG_GATE = {
    'Pegasus':   ['earlymodernrocketry', 'largeVolumeContainment'],          # split 2026-12-08
    'SmallSolid': ['modernrocketry', HPF],
    'Shuttle':   ['experimentalRocketry', HPF],
    'EELV':      ['experimentalRocketry', HPF],
    'DeltaIV':   ['experimentalRocketry', HPF],
    'Energia':   ['experimentalRocketry', HPF],
    'Falcon':    ['experimentalmodernrocketry', HPF],
    'Electron':  ['experimentalmodernrocketry', HPF],
    'Zhuque2':   ['experimentalmodernrocketry', HPF],   # earlier than Zhuque-3 (2026-12-08)
    'Saturn2':   ['giganticRocketry', HPF],
    'Artemis':   ['giganticRocketry', HPF],
    'Zhuque3':   ['cuttingedgerocketry', HPF],
    'NewSpace':  ['cuttingedgerocketry', HPF],
    'Starship':  ['cuttingedgerocketry', SFS],
    'Starship3': ['nearfuturerocketry', SFS],
    'MEK':       ['colossalRocketry', HPF],             # Colossal for its engines; its only tank is tiny
}
# small launchers are cheap side branches: 25% of the tier (hardware 12.5%) instead of 50% / 25%
PROG_SHARE = {'Electron': (0.25, 0.125), 'Zhuque2': (0.25, 0.125), 'Pegasus': (0.25, 0.125), 'SmallSolid': (0.25, 0.125),
              'DeltaIV': (0.25, 0.125),
              'TitanLDC': (0.375, 0.1875)}   # tank-only family: between a full program and a small launcher
# program that must be researched first (drawn as a line from the previous program, 2026-12-08)
PROG_AFTER = {'DeltaIV': 'EELV'}
PHWNAME = {'Shuttle': 'Space Shuttle Hardware', 'EELV': 'Titan IV, Delta II & Atlas II/III Hardware', 'DeltaIV': 'Delta IV & Atlas V Hardware',
           'Pegasus': 'Pegasus Hardware',
           'TitanLDC': 'Titan LDC Hardware', 'Starship3': 'Starship Block 3 Hardware', 'SmallSolid': 'Taurus, Athena & Minotaur Hardware',
           'Falcon': 'Falcon & Dragon Hardware', 'Electron': 'Electron & Astra Hardware', 'Energia': 'Energia & Zenit Hardware',
           'Zhuque2': 'Zhuque-2 Hardware', 'Saturn2': 'Saturn II & MLV Hardware', 'Artemis': 'SLS & Orion Hardware',
           'Starship': 'Starship Hardware', 'NewSpace': 'Vulcan, Neutron & Terran Hardware', 'Zhuque3': 'Zhuque-3 Hardware',
           'MEK': 'Mars Expedition Hardware'}
REL = {p['name']: p.get('rel') or '' for p in NEW}


def prog_key(nat, r, era, mod, name):
    rel = REL.get(name, '')
    if mod == 'Cormorant Aeronology': return 'Shuttle'
    if mod in ('TundraExploration', 'KerbalReusabilityExpansion'): return 'Falcon'
    if mod == 'StarshipExpansionProject': return 'Starship3' if name.startswith('SEP_26_') else 'Starship'   # SEP_26 = Block 3 / Raptor 3
    if mod == 'Bluedog_DB' and nat == 'US':
        if name.startswith('bluedog_LDC_'): return 'TitanLDC'                      # Titan Large Diameter Core
        if re.match(r'bluedog_(SRMU$|Titan4_|CELV_|Atlas_CELV_)', name): return 'EELV'   # Titan IV + Atlas II/III
        # chronology fix: 1980s-2000s rockets BDB files with its 1960s families
        if re.match(r'bluedog_(Delta2_|DeltaK_|DeltaIII_|Titan3_Commercial|IUS_)', name): return 'EELV'   # Delta II/III, Titan III Commercial, IUS
        if re.match(r'bluedog_(Pegasus_|HAPS_)', name): return 'Pegasus'
        if re.match(r'bluedog_(Taurus_|Athena3?_|Minotaur1?_|Peacekeeper_)', name): return 'SmallSolid'
        if re.match(r'bluedog_(AtlasV_|DeltaIV_|Delta4_|DCSS_|CentaurIII_|MB60$|Delta_GEM60$)', name): return 'DeltaIV'   # 2002 EELVs (GEM-60 flew only on Delta IV M+)
    if mod == 'Benjee10_Orion': return 'Artemis'
    if mod == 'KODS':
        if 'Parts/Zhuque3' in rel: return 'Zhuque3'
        if 'Parts/Zhuque/' in rel: return 'Zhuque2'
        if re.search(r'Parts/(Astra|Electron|Helios)/', rel): return 'Electron'
        return 'NewSpace'
    if r in ('Eng', 'Tank', 'Struct', 'Sys') and era in (1000, 1500):
        if mod == 'Bluedog_DB' and nat == 'US' and era == 1000 and re.match(r'bluedog_saturn_', name, re.I):
            return 'Saturn2'   # Saturn II and Saturn MLV share one program node (merged 2026-12-08)
        if mod == 'Bluedog_DB' and nat == 'US': return 'EELV' if era == 1000 else 'Artemis'
        if mod in ('Tantares', 'TantaresLV') and nat == 'SU': return 'Energia' if era == 1000 else 'MEK'
    return None


PROG = collections.defaultdict(list)
PROGHW = collections.defaultdict(list)   # (side, program) -> structures for that program's hardware node
_hw_moves = []
for key in list(assign):
    nat, r, era = key
    if r == 'Stn': continue
    keep = []
    for it in assign[key]:
        if it[1].startswith('pp_vv'): continue   # Plume Party vapor-vent FX parts (also shipped by PhotonCorp): leave alone
        k = prog_key(nat, r, era, it[0], it[1])
        if k and (nat, k) in PROG_ERA:
            if r == 'Struct':   # structures go to the program's own hardware node
                PROGHW[(nat, k)].append(it)
            else:
                PROG[(nat, k)].append(it)
        else: keep.append(it)
    assign[key] = keep
for key, it in _hw_moves:
    assign[key].append(it)

# Extra Space Shuttle content from other mods (requested 2026-12-07), read from the last launch's cache:
#   Mini Kerbal Shuttle               - its launch stack only (tank, SRB, cap, separator); the orbiter stays
#   ORANGES                           - only the Shuttle-specific parts: STS external tank, its umbilical
#                                       decoupler and the SRB mounting bracket. Everything else in ORANGES
#                                       (inline ET, LRBs, Shuttle-C, sidemount, Jupiter, NLS...) keeps its
#                                       balanced main-tree node.
#   Added 2026-12-08 (boosters, tanks and engines only, plus the hardware that goes with them):
#   PhotonCorp                        - RSRB-4, the real 4-segment Shuttle SRB, and its radial separator.
#                                       The other RSRB sizes, the nose and the avionics keep their nodes.
#   ORANGES                           - the Shuttle Liquid Rocket Booster: LRB tank, engine mount, nose, separator
#   Rocket Motor Menagerie            - the RS-25 family as flown/studied for the Shuttle: Cotopaxi (69:1),
#                                       Osorno (50:1), Kilimanjaro (35:1). Later derivatives (Ceraunius,
#                                       Ishtar, Arsia) keep their main-tree nodes.
#   Cormorant Aeronology              - its two External Tank decouplers (3.75m / 5m) -> Space Shuttle Hardware
#   Added 2026-12-09 (user): the 5 m external-tank end pieces, so a Shuttle stack can't be built from the
#   main tree without the program. The plain NR 5 m tanks stay in High Performance Fuel Systems.
#   Near Future Launch Vehicles       - NR-C-12800 Fuelled Nosecone and NR-C-6400 Rounded Nosecone (ET nose/cap)
#   ORANGES                           - Olympus-ET-SDLV Type A inline 5 m tank (derived from the STS ET)
#   Not included on purpose: stock parts (stay in the main tree) and the orbiter kits (spaceplane nodes).
SHUTTLE_EXTRA = [
    ('MKShuttle', lambda n, t: n in ('LFTRocket', 'SolidBooster', 'SolidBoosterCap', 'SRBDecoupler')),
    ('ORANGES', lambda n, t: n in ('oranges_ET_STS', 'oranges_ET_STS_Decoupler', 'oranges_ET_SRB_Mount',
                                   'oranges_lrb_hydrolox_tank', 'oranges_lrb_hydrolox_mount4x',
                                   'oranges_lrb_nose', 'oranges_lrb_radialDecoupler3125',
                                   'oranges_ET_Inline')),
    ('NearFutureLaunchVehicles', lambda n, t: n in ('nflv-fueltank-nosecone-5-1', 'nflv-fueltank-round-5-1')),
    ('PhotonCorp', lambda n, t: n in ('PC_4Seg_RSRM', 'PC_RSRM_RadialDecoupler')),
    ('RocketMotorMenagerie', lambda n, t: n in ('rmm_cotopaxi', 'rmm_osorno', 'rmm_kilimanjaro')),
    ('Cormorant Aeronology', lambda n, t: n in ('ETdecoupler', 'ETdecoupler5m')),
]
SHUTTLE_HW = {'oranges_lrb_nose'}   # filed as 'Engine' by its mod, but it is booster hardware
if os.path.exists(_BASE):
    _have = {it[1] for its in PROG.values() for it in its}
    for bp in json.load(open(_BASE, encoding='utf-8'))['parts']:
        mod = (bp['url'] or '').split('/')[0]
        v = {}
        for k2, x in bp['values']: v.setdefault(k2, x)
        n, t = v.get('name'), v.get('title') or ''
        if not n or n in _have or (v.get('TechHidden') or '').lower() == 'true': continue
        for m, rule in SHUTTLE_EXTRA:
            if mod == m and rule(n, t):
                if v.get('category') in ('Coupling', 'Structural', 'Aero', 'Payload') or n in SHUTTLE_HW:
                    PROGHW[('US', 'Shuttle')].append((mod, n, t))        # -> Space Shuttle Hardware
                else:
                    PROG[('US', 'Shuttle')].append((mod, n, t))
                _have.add(n); break

proj = []
# x positions: spread each modern bracket to the right inside the launch-vehicle gap
_px = {300: COLX[300] + DX['US'] - 69,   # Pegasus: midway between the era-160 Eastern node and the NATO Saturn IB project
       550: COLX[550] + DX['US'] - 59,   # Taurus/Minotaur: midway between the era-300 Eastern node and the NATO Saturn V project
       1000: -970, 1500: -560, 2250: -560}
# fixed x for a program that does not fit the left-to-right run of its bracket
PROG_X = {'TitanLDC': COLX[550] + DX['SU'] + 56}   # right of the era-550 Eastern node, before the Shuttle bracket
for s, e, k, title, icon, desc in sorted(PROGRAMS, key=lambda p: (p[1], p[0] != 'US')):
    items = PROG.get((s, k), [])
    if not items: continue
    parents = [(g, 'BOTTOM', 'TOP') if shifted(CORE[g]['y']) > PROJ_Y['LV'] else (g, 'TOP', 'BOTTOM') for g in PROG_GATE.get(k, GATE['LV'][e])]
    if k in PROG_AFTER: parents.append((f'sdi{SIDE[s]}_PRG_{PROG_AFTER[k]}', 'RIGHT', 'LEFT'))
    share, hshare = PROG_SHARE.get(k, (None, None))
    if e == 1500: _px[1500] = max(_px[1500], _px[1000] + 18)   # leave a gap after the Shuttle-era bracket
    if e == 2250: _px[2250] = max(_px[2250], _px[1500] + 18)   # Colossal tier after the Artemis-era bracket
    x = PROG_X.get(k, _px[e])
    proj.append(dict(id=f'sdi{SIDE[s]}_PRG_{k}', nat=s, t='PRG', era=e, title=title, items=items, parents=parents,
                     x=x, y=PROJ_Y['LV'], icon=icon, desc=desc, share=share))
    hw = PROGHW.get((s, k), [])
    if hw:   # the program's own hardware node, straight in line with it in the hardware gap
        hparents = [(g, 'BOTTOM', 'TOP') if shifted(CORE[g]['y']) > PROJ_Y['HW'] else (g, 'TOP', 'BOTTOM') for g in GATE['HW'][e]]
        proj.append(dict(id=f'sdi{SIDE[s]}_PHW_{k}', nat=s, t='PHW', era=e, title=PHWNAME[k], items=hw, parents=hparents,
                         x=x, y=PROJ_Y['HW'], icon=STRICON[e], share=hshare,
                         desc=f'structures for {title}: adapters, interstages, decouplers, engine mounts, fins and fairings'))
    if k not in PROG_X: _px[e] += 58   # 58, not 72: at 72 the row ran past the R&D screen's right edge (2026-12-09)
for (s2, k2), its in PROGHW.items():
    assert (s2, k2) in PROG_ERA, k2

for nat in ('US', 'SU'):
    for t, rows in TYPES.items():
        for era in COLS:
            items = [it for r in rows for it in assign.get((nat, r, era), [])]
            if not items: continue
            parents = []
            for gid in GATE[t][era]:
                gy = shifted(CORE[gid]['y'])
                parents.append((gid, 'BOTTOM', 'TOP') if gy > PROJ_Y[t] else (gid, 'TOP', 'BOTTOM'))
            title = (HWBASE[nat][era] + ' Hardware') if t == 'HW' else NAME[(nat, t)][era]
            assert era in GATE[t], (t, era)
            proj.append(dict(id=pid(nat, t, era), nat=nat, t=t, era=era, title=title, items=items, parents=parents,
                             x=COLX[era] + DX[nat], y=PROJ_Y[t]))

# ---------------- nodes file ----------------
L = []
w = L.append
w('// ==========================================================================================')
w('//  SheepDog Institute Overhaul - Space Program Projects (tech nodes)')
w('// ==========================================================================================')
w('//  Optional national "project" nodes for direct replica parts. Each main-tree node of an era')
w('//  unlocks two optional projects: NATO (US, European, Japanese replicas: BDB, Artemis kit,')
w('//  Starship, Tundra, Tundra Technologies Gaira, KODS, Kerbal Reusability, Cormorant shuttle stack) and Eastern Bloc')
w('//  (Soviet/Russian and Chinese replicas: Tantares, Tantares LV, KODS Zhuque, BDB Chinese parts).')
w('//')
w('//  Project types and where they hang (one per side per era, only if it has parts):')
w('//    _LV_  launch vehicle = engines + tanks   needs the rocketry node AND the fuel tank node')
w('//                                             of the era; it sits between them.')
w('//    _SC_  spacecraft     = crew + systems    needs the command-module node of the era.')
w('//    _HW_  hardware       = structures        needs the construction node of the era.')
w('//          (landing legs go with the spacecraft or program they belong to, not hardware)')
w('//  Spacecraft tanks/engines (service modules etc.) sit in the launch vehicle project that flew them.')
w('//    _ST_  space station  = every part of one station (modules, equipment, structure)')
w('//                                             needs the life support / habitation node of the era.')
w('//    _PRG_ modern program = one node per rocket family in the Shuttle (1000) and Artemis (1500)')
w('//                           brackets: engines, tanks, crew vehicle and legs. Needs the same')
w('//                           rocketry + fuel tank nodes as that era. Replaces era 1000/1500 _LV_.')
w('//    _PHW_ program hardware = each program own structures node (e.g. Starship Hardware), in line with')
w('//                           its program in the hardware gap; needs the era construction node.')
w('//         NATO 300: Pegasus    550: Taurus, Athena & Minotaur (modern line), Titan LDC (heavy line)')
w('//         NATO 1000: Space Shuttle, Titan IV Delta II & Atlas II/III, Delta IV & Atlas V (after it),')
w('//                    Falcon & Dragon, Electron & Astra')
w('//         NATO 1500: Saturn II & MLV, Project Artemis (SLS & Orion), Starship, Vulcan Neutron & Terran')
w('//         Eastern Bloc 1000: Energia & Zenit, Zhuque-2    1500: Zhuque-3, Mars Expedition')
w('//                                             needs the life support / habitation node of the era.')
w('//  Projects do NOT chain to the previous project: each only needs its main-tree node(s).')
w('//  Node cost: 50% of the era cost for launch vehicles, programs, spacecraft and stations;')
w('//  25% for hardware (they are optional and always behind their main-tree gate).')
w('//  NATO sits just left of the era column, Eastern Bloc just right.')
w('//  Room for them is made by SpaceProgramProjects_Shift.cfg (moves main-tree rows up).')
w('//')
w('//  Generated by Tools/SpaceProgramProjects/gen_projects.py - change it and re-run rather than hand-editing.')
w('//  Part placement: the "Space Program Projects" section at the end of each mod\'s own')
w('//  TechTree cfg (BDB_*_Tech.cfg, KODSTech.cfg, ...). Replaces the old left-hand')
w('//  "Space Program Lines" grid (ids sdiUS_* / sdiSU_*), 2026-12-07.')
w('// ==========================================================================================')
w('')
w('@TechTree:NEEDS[CommunityTechTree]:FINAL')
w('{')
PTITLE = {p['id']: p['title'] for p in proj}
for nat in ('US', 'SU'):
    for t in ('LV', 'PRG', 'SC', 'HW', 'PHW', 'ST'):
        ps = [p for p in proj if p['nat'] == nat and p['t'] == t]
        if not ps: continue
        w(f'    // ----- {NAT[nat]} {TYPENAME[t]} projects -----')
        for p in ps:
            mods = sorted({MODNEEDS[m] for m, _, _ in p['items'] if MODNEEDS[m]})
            gates = ' and '.join((CORE[g]['title'] if g in CORE else PTITLE[g]) for g, _, _ in p['parents'])
            w('    RDNode' + (f':NEEDS[{"|".join(mods)}]' if mods else ''))
            w('    {')
            w(f'        id = {p["id"]}')
            w(f'        title = {p["title"]}')
            what = p['desc'] if t in ('PRG', 'PHW') else f'real-world {TYPEDESC[t]}'
            w(f'        description = Optional {SIDEDESC[nat]} project from the {ERA[nat][p["era"]]} era: {what}. Requires {gates}.')
            w(f'        cost = {proj_cost(p)}')
            w('        hideEmpty = False')
            w('        anyToUnlock = False')
            icon = p["icon"] if t in ("PRG", "PHW") else ICONS[t](nat, p["era"])
            if os.path.exists(os.path.join(PROJICONS, p['id'] + '.png')):   # own project icon wins
                icon = 'S-D-I-Overhaul/icons/projects/' + p['id']
            elif '/rp0_' in icon or '/cwp_' in icon:   # borrowed RP-1 / Cold War icons are not shipped with the mod
                icon = STOCKICON[t]
            w(f'        icon = {icon}')
            w(f'        pos = {p["x"]},{p["y"]:g},0')
            w('        scale = 0.6')
            for g, lf, lt in p['parents']:
                w('        Parent')
                w('        {')
                w(f'            parentID = {g}')
                w(f'            lineFrom = {lf}')
                w(f'            lineTo = {lt}')
                w('        }')
            w('    }')
        w('')
w('}')
nodes_txt = '\r\n'.join(L) + '\r\n'

# ---------------- shift file ----------------
S = []
w = S.append
w('// ==========================================================================================')
w('//  SheepDog Institute Overhaul - Space Program Projects (tree spacing)')
w('// ==========================================================================================')
w('//  Opens three horizontal gaps in the main tree so the project nodes fit next to their parents.')
w('//  Every main-tree node at or above a threshold height (KSP "pos" y) is moved up:')
for th, s, why in BANDS:
    w(f'//    y >= {th:<5} +{s}   ({why})')
w('//  The moves add up, so the rocketry rows go up by the sum of all three gaps.')
w('//')
w('//  Positions here are ABSOLUTE, computed from the tree as it loaded on the last game launch.')
w('//  If you later change a node position in S_D_I-TechTree.cfg, re-run gen_projects.py (or')
w('//  fine-tune in the tech tree viewer, whose zzzLayout file is applied after this one).')
w('//  Generated by Tools/SpaceProgramProjects/gen_projects.py.')
w('// ==========================================================================================')
w('')
w('@TechTree:NEEDS[CommunityTechTree]:FINAL')
w('{')
moved = 0
for i, n in sorted(CORE.items(), key=lambda kv: (kv[1]['y'], kv[1]['x'])):
    ny = shifted(n['y'])
    if ny == n['y']: continue
    moved += 1
    w(f'    @RDNode:HAS[#id[{i}]] {{ @pos = {n["x"]:g},{ny:g},{n["z"]:g} }}')
w('}')
shift_txt = '\r\n'.join(S) + '\r\n'

# ---------------- part placement: one generated section per mod cfg (2026-12-09) ----------------
# Each project part is placed in its own mod's TechTree cfg (user rule: parts are adjusted in the
# mod's own file, not one big file), inside a marked section at the END of that file, so it wins over
# any wildcard patch above it. Hand-written lines outside the markers are never touched.
# parthomes.json maps part -> cfg (relative to TechTree/); a part not listed there falls back to its
# mod's main file (PARTHOME_DEFAULT). Add new mods to both tables.
TTDIR = os.path.dirname(OUTDIR)
PARTHOMES = json.load(open(os.path.join(HERE, 'parthomes.json'), encoding='utf-8'))
PARTHOME_DEFAULT = {
    'Bluedog_DB': 'BlueDog_DB_Tech/BDB_Generic_Tech.cfg', 'Tantares': 'Tantares_Tech/TantaresTechUpdated.cfg',
    'TantaresLV': 'Tantares_Tech/TantaresTechUpdated.cfg', 'KODS': 'KODSTech.cfg', 'Benjee10_Orion': 'Benjee10/ACTTech.cfg',
    'StarshipExpansionProject': 'StarshipTech.cfg', 'TundraExploration': 'TundraTech.cfg',
    'TundraTechnologies': 'TundraExplorTech.cfg', 'KerbalReusabilityExpansion': 'ResuablityTech.cfg',
    'Cormorant Aeronology': 'CormorantTech.cfg', 'MKShuttle': 'MiniKerbalShuttle.cfg', 'ORANGES': 'ORANGESTech.cfg',
    'PhotonCorp': 'PhotonCorpTech.cfg', 'RocketMotorMenagerie': 'RocketMotorMenagerieTec.cfg',
    'NearFutureLaunchVehicles': 'Nerta/NFLVTech.cfg', 'Benjee10_shuttleOrbiter': 'Benjee10/SOCKTech.cfg'}
SEC_BEGIN = '// ==== BEGIN Space Program Projects - generated by Tools/SpaceProgramProjects/gen_projects.py, do not edit by hand ===='
SEC_END = '// ==== END Space Program Projects ===='
NEWFILE = '// SheepDog Institute Overhaul - tech placement for'
SEC_RE = re.compile(r'(?:\r?\n)*' + re.escape(SEC_BEGIN) + r'.*?' + re.escape(SEC_END) + r'[ \t]*(?:\r?\n)?', re.S)

perfile = collections.defaultdict(list)   # cfg -> [(project, mod, [(name, title)])]
for p in proj:
    groups = collections.defaultdict(list)
    for m, n, t in sorted(p['items'], key=lambda t: t[1]):
        f = PARTHOMES.get(n) or PARTHOME_DEFAULT.get(m)
        assert f, f'no home cfg for {m} part {n}: add the mod to PARTHOME_DEFAULT'
        groups[(f, m)].append((n, t))
    for (f, m), lst in groups.items(): perfile[f].append((p, m, lst))

def section(entries, nl):
    L = [SEC_BEGIN,
         '//  Moves this mod\'s replica parts into their NATO / Eastern Bloc project nodes',
         '//  (the nodes are defined in zzSpaceProgramLines/SpaceProgramProjects_Nodes.cfg).',
         '//  Kept at the end of the file so it overrides any wildcard patch above it.', '']
    for p, m, lst in entries:
        L.append(f'// ---- {p["id"]}  ({p["title"]})')
        for n, t in lst: L.append(f'//   {n}  = {loc(t)}')
        needs = f':NEEDS[{MODNEEDS[m]}]' if MODNEEDS[m] else ''
        L += [f'@PART[{"|".join(n.replace(" ", "?") for n, _ in lst)}]{needs}:FINAL', '{',
              f'    %TechRequired = {p["id"]}', '}', '']
    L.append(SEC_END)
    return nl.join(L) + nl

sec_files = 0
for dp, dns, fs in os.walk(TTDIR):
    dns[:] = [d for d in dns if d not in ('zzSpaceProgramLines', 'zzzLayout')]
    for fn in fs:
        if fn.lower().endswith('.cfg'):
            rel = os.path.relpath(os.path.join(dp, fn), TTDIR).replace(os.sep, '/')
            perfile.setdefault(rel, [])
for rel, entries in sorted(perfile.items()):
    path = os.path.join(TTDIR, rel)
    old = open(path, encoding='utf-8-sig', newline='').read() if os.path.exists(path) else ''
    nl = '\n' if old and old.count('\r\n') * 2 < old.count('\n') else '\r\n'
    body = SEC_RE.sub('', old).rstrip(' \t\r\n')
    if not entries:
        if old == body or (old and SEC_BEGIN not in old): continue
        if not body or body.startswith(NEWFILE) and '\n' not in body: os.remove(path); continue   # generator-made file, now empty
        new = body + nl
    else:
        if not body:
            mods = sorted({m for _, m, _ in entries})
            body = f'{NEWFILE} {", ".join(mods)} parts'
        new = body + nl + nl + section(entries, nl)
        sec_files += 1
    if new != old:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w', encoding='utf-8', newline='').write(new)

os.makedirs(OUTDIR, exist_ok=True)
_old_parts = os.path.join(OUTDIR, 'SpaceProgramProjects_Parts.cfg')   # replaced by the per-mod sections
if os.path.exists(_old_parts): os.remove(_old_parts)
for _fn, _txt in (('SpaceProgramProjects_Nodes.cfg', nodes_txt), ('SpaceProgramProjects_Shift.cfg', shift_txt)):
    open(os.path.join(OUTDIR, _fn), 'w', encoding='utf-8', newline='').write(_txt)
print('wrote', OUTDIR, '+ part sections in', sec_files, 'mod cfgs')
print('projects', len(proj), 'parts', sum(len(p['items']) for p in proj), 'core nodes moved', moved,
      'proj y', PROJ_Y, 'rocketry ->', shifted(1551))
for p in proj:
    print(f"{p['id']:18s} {len(p['items']):4d}  {p['title']:28s} @{p['x']},{p['y']:g} <- {', '.join(g for g, _, _ in p['parents'])}")
