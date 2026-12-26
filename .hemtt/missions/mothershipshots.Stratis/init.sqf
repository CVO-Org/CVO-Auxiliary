// Ship shots: pictures of the ship prototype at sea, in the profile's Screenshots folder, cvo_mothership/<name>.png:
//   ship_bow_quarter, ship_stern_quarter, ship_side, ship_top      the whole ship (helipad 2.5 m below deck)
//   ship_pad, ship_ramp_top, ship_gate                             helipad well, the ramp's opening in the deck, the gate in the stern
//   ship_side_low, ship_walkway                                    from a boat's height: what the sunk deck hides; on a catwalk
//   ship_side_ramp                                                 the side ramp let down to the water (the stern ramp is level in ship_gate)
//   ship_bow_low, ship_stern_low, ship_front, ship_stern_top       the shape of bow, stern and the hull's cross section
//   ship_block, ship_mess, ship_stairs, ship_common, ship_bridge,   the bridge block: from the deck, its rooms, the stairwell, the wheelhouse,
//   ship_bridge_view, ship_roof                                    the view from it, the open roof behind it
//   ship_corridor, ship_storage, ship_quarters                     the rooms in the hull forward of the hangar
//   ship_hangar, ship_hangar_ramp, ship_room                       inside: hangar, the ramp's lower end, the room under the pad
//   bow_well20, bow_flat, bow_hold, bow_hold_inside                the other bows, each on its own ship
// The RPT gets "[cvo_mothership][mothershipshots] ..." lines: one "shot|<name>|true" per picture, "done|true" at the end,
// and "check|..." lines with what was measured: are the parts where the config puts them, do people stand on every floor,
// does a truck get from the hangar up the ramp to the deck, do the helicopters rest on their pads, how close are a Mi-8's blades to the deck.
// Screenshots need HDR quality >= 16 and no -profiles parameter. The screenshot command leaves out the UI.
//
// Run it chained last, after a modset:  hemtt launch default mothershipshots

if !( hasInterface ) exitWith {};

// the backslash written as a character code, so no tool reads it as an escape
#define FOLDER ("cvo_mothership" + toString [92])
// heights in the ship's plans, above the waterline
#define DECK 6.5
#define FLOOR 2
// the hull's upper edge: catwalks, stern, the bow's deck
#define FORE 8.5
// the placed object is the fore section: its origin lies this far forward of the middle of the ship
#define PLACED_AT (-7.75)

mothershipshots_fnc_log = { diag_log text ("[cvo_mothership][mothershipshots] " + (_this joinString "|")); };

// a moment after the camera jumps (camCommit 0) for the motion blur to settle, and a few frames after the shot, as the
// file is written a few frames later - moving on too early puts the next view into it
mothershipshots_fnc_shot = {
    params ["_name"];
    uiSleep 0.6;
    private _ok = screenshot (FOLDER + _name + ".png");
    if !( _ok ) then { ["ERROR", "screenshot failed", _name] call mothershipshots_fnc_log; };
    private _frame = diag_frameNo;
    waitUntil { diag_frameNo > _frame + 2 };
    ["shot", _name, str _ok] call mothershipshots_fnc_log;
    _ok
};

// A place in a ship's plans [across (+ is starboard), forward of the middle of the ship, height above the waterline] in the world (ASL).
// The ships of this mission stand upright at sea level and head north, so this is a plain sum. _middle: where the ship's middle is.
mothershipshots_fnc_at = {
    params ["_middle", "_place"];
    [(_middle select 0) + (_place select 0), (_middle select 1) + (_place select 1), _place select 2]
};

// a ship with its middle at a place, all parts in position
mothershipshots_fnc_ship = {
    params ["_class", "_middle"];
    private _ship = createVehicle [_class, [0, 0, 0], [], 0, "CAN_COLLIDE"];
    _ship setDir 0;
    _ship setPosASL [_middle select 0, (_middle select 1) + PLACED_AT, 0];
    [_ship, false, false] call cvo_mothership_fnc_assemble;
    private _parts = _ship getVariable ["cvo_mothership_parts", []];
    ["check", "ship", _class, "parts", _parts apply { [typeOf _x, ((getPosWorld _x) select 1) - (_middle select 1), (boundingBoxReal _x) select [0, 2]] }] call mothershipshots_fnc_log;
    _ship
};

// a helicopter set down at a height on the pad; _forward: where its middle goes
mothershipshots_fnc_heli = {
    params ["_classes", "_middle", "_forward", "_height"];
    private _class = _classes select ((_classes findIf { isClass (configFile >> "CfgVehicles" >> _x) }) max 0);
    private _heli = createVehicle [_class, [0, 0, 1000], [], 0, "CAN_COLLIDE"];
    _heli setDir 0;
    _heli setPosASL ([_middle, [0, _forward, _height + 0.5]] call mothershipshots_fnc_at);
    _heli setVelocity [0, 0, 0];
    _heli
};

// how it stands after settling. The main rotor's solid shape gives the lowest point of the stopped blades
mothershipshots_fnc_heliCheck = {
    params ["_where", "_heli", "_middle"];
    private _rotor = _heli selectionPosition ["velka vrtule", "Geometry", "BoundingBox"];
    ["check", "helicopter", _where, typeOf _heli, "wheels at height", (getPosASL _heli) select 2, "damage", damage _heli, "alive", alive _heli,
        "forward", ((getPosWorld _heli) select 1) - (_middle select 1),
        "blades from height", ((getPosWorld _heli) select 2) + ((_rotor select 0) select 2),
        "blades above deck", ((getPosWorld _heli) select 2) + ((_rotor select 0) select 2) - DECK,
        "rotor across", ((_rotor select 1) select 0) - ((_rotor select 0) select 0),
        "solid box", (boundingBoxReal [_heli, "Geometry"]) select [0, 2]] call mothershipshots_fnc_log;
};

[] spawn {
    if ( isClass (configFile >> "CfgPatches" >> "cba_settings") ) then {
        waitUntil { missionNamespace getVariable ["cba_settings_ready", false] };
    };
    waitUntil { !isNull player && { time > 1 } };
    uiSleep 1;

    // fixed light and weather, so pictures of different runs compare
    setDate [2035, 6, 21, 12, 0];
    0 setFog 0;
    0 setOvercast 0;
    forceWeatherChange;
    showCinemaBorder false;
    cameraEffectEnableHUD false;
    setViewDistance 3000;
    setObjectViewDistance 3000;

    // --- scene: open water, the first place that is deep enough for the 6 m below the waterline
    private _sites = [[800, 800], [600, 4000], [7500, 7500], [4000, 800]];
    private _site = _sites select (((_sites findIf { getTerrainHeightASL _x < -15 }) max 0));
    ["check", "site", _site, "seabed", getTerrainHeightASL _site] call mothershipshots_fnc_log;

    // the main ship, and one ship for each other bow, 250 m apart
    private _mi8 = ["RHS_Mi8mt_vvs", "RHS_Mi8AMT_vvs", "I_Heli_Transport_02_F"];
    private _small = ["I_Heli_light_03_unarmed_F", "B_Heli_Light_01_F"];
    private _ship = ["cvo_mothership_ship", _site] call mothershipshots_fnc_ship;
    private _others = [
        ["cvo_mothership_ship_well20", "bow_well20", _mi8, 28.5, FORE - 2, 200],
        ["cvo_mothership_ship_flat", "bow_flat", _mi8, 28.5, FORE, 400],
        ["cvo_mothership_ship_hold", "bow_hold", _small, 30.5, FLOOR, 600]
    ] apply {
        _x params ["_class", "_name", "_helis", "_forward", "_height", "_east"];
        private _middle = [(_site select 0) + _east, _site select 1];
        [_name, _middle, [_class, _middle] call mothershipshots_fnc_ship, [_helis, _middle, _forward, _height] call mothershipshots_fnc_heli]
    };
    private _heli = [_mi8, _site, 28.5, FORE - 2.5] call mothershipshots_fnc_heli;

    // the ramps: closed at first. Where is the free end of each, closed and let down? Then the stern ramp level, the side ramp down to the water
    private _stern = (_ship getVariable ["cvo_mothership_parts", []]) select 0;
    private _tips = { ["ramp_stern_tip", "ramp_side_tip"] apply { (_stern modelToWorldWorld (_stern selectionPosition _x)) vectorDiff [_site select 0, _site select 1, 0] } };
    uiSleep 0.5;
    ["check", "ramps", "closed", "free ends [across, forward, height]", call _tips, "phases", ["ramp_stern", "ramp_side"] apply { _stern animationSourcePhase _x }] call mothershipshots_fnc_log;
    private _set = [[_ship, "stern", 0, true] call cvo_mothership_fnc_ramp, [_ship, "side", -19, true] call cvo_mothership_fnc_ramp];
    uiSleep 0.5;
    ["check", "ramps", "stern level, side down 19 degrees", "free ends [across, forward, height]", call _tips, "set", _set,
        "phases", ["ramp_stern", "ramp_side"] apply { _stern animationSourcePhase _x }] call mothershipshots_fnc_log;
    // a car in the vehicle park: what does the wall hide of it?
    private _car = createVehicle ["C_Offroad_01_F", [0, 0, 1000], [], 0, "CAN_COLLIDE"];
    _car setDir 0;
    _car setPosASL ([_site, [6, -15, DECK + 0.3]] call mothershipshots_fnc_at);

    // people: on every floor. They only stay at these heights if the floor can be walked on
    private _group = createGroup civilian;
    private _people = [
        ["hangar", [0, -40, FLOOR + 0.2], FLOOR], ["deck ramp, half way", [-7, -17.5, FLOOR + 2.6], FLOOR + 2.25], ["corridor", [0, 5, FLOOR + 0.2], FLOOR],
        ["room under the pad", [0, 25, FLOOR + 0.1], FLOOR], ["pad", [6, 20, FORE - 2.3], FORE - 2.5], ["strip beside the well", [10.25, 25, FORE + 0.2], FORE],
        ["well stair, half way", [-8.8, 15.5, FORE - 1], FORE - 1.25], ["bow", [0, 46, FORE + 0.2], FORE],
        ["catwalk", [10.25, -5, FORE + 0.2], FORE], ["port catwalk, beside the ramp", [-10.25, -15, FORE + 0.2], FORE],
        ["catwalk beside the bridge block", [10.25, -40, FORE + 0.2], FORE], ["stern deck", [0, -51.2, FORE + 0.2], FORE],
        ["slope to the catwalk, half way", [8.75, 10.5, DECK + 1.3], DECK + 1],
        ["stern ramp, at its end", [0, -58.5, FLOOR + 0.2], FLOOR], ["stern corner", [7, -49.5, FORE + 0.2], FORE],
        // the rooms: the bridge block's floors lie 3 m apart, the wheelhouse stands on its roof
        ["mess", [-2, -38, DECK + 0.2], DECK], ["hangar stair, half way", [8.75, -32.1, FLOOR + 2.6], FLOOR + 2.25],
        ["stair to the common room, half way", [7.625, -36.25, DECK + 1.8], DECK + 1.5], ["common room", [-2, -38, DECK + 3.2], DECK + 3],
        ["stair to the office, half way", [6.375, -36.25, DECK + 4.8], DECK + 4.5], ["office", [-4.5, -36, DECK + 6.2], DECK + 6],
        ["stair to the bridge, half way", [7.625, -36.25, DECK + 7.8], DECK + 7.5], ["bridge", [0, -32, DECK + 9.2], DECK + 9],
        ["roof deck", [5, -42.5, DECK + 9.2], DECK + 9],
        ["storage room", [-5.6, -2.2, FLOOR + 0.2], FLOOR], ["quarters", [5.6, 7.7, FLOOR + 0.2], FLOOR],
        // the main deck over the rooms, near where the player is put: in one run the player ended a deck lower
        ["main deck over the quarters", [3, -3, DECK + 0.2], DECK], ["main deck over the storage", [-3, 4, DECK + 0.2], DECK], ["bow, far forward", [0, 52.5, FORE + 0.2], FORE], ["side ramp, half way", [12.75, -37.5, FLOOR - 0.6], FLOOR - 0.98]
    ] apply {
        _x params ["_where", "_at", "_expected"];
        private _man = _group createUnit ["C_man_1", [0, 0, 0], [], 0, "NONE"];
        _man setPosASL ([_site, _at] call mothershipshots_fnc_at);
        _man setDir 0;
        _man disableAI "MOVE";
        [_where, _man, _expected]
    };
    player setPosASL ([_site, [3, -5, DECK + 0.2]] call mothershipshots_fnc_at);
    ["check", "player", "put on the open deck", "height", (getPosASL player) select 2, "speed", velocity player, "stance", animationState player] call mothershipshots_fnc_log;
    _people pushBack ["open deck", player, DECK];

    // a truck in the hangar, in line with the ramp
    private _truck = createVehicle ["B_Truck_01_transport_F", [0, 0, 1000], [], 0, "CAN_COLLIDE"];
    _truck setDir 0;
    _truck setPosASL ([_site, [-7, -38, FLOOR + 0.4]] call mothershipshots_fnc_at);
    _truck setVelocity [0, 0, 0];

    uiSleep 8;  // let everything settle
    {
        _x params ["_where", "_man", "_expected"];
        private _height = (getPosASL _man) select 2;
        ["check", "person", _where, "height", _height, "expected", _expected, "ok", abs (_height - _expected) < 0.3 && { alive _man }] call mothershipshots_fnc_log;
    } forEach _people;
    ["main ship", _heli, _site] call mothershipshots_fnc_heliCheck;
    { [_x select 0, _x select 3, _x select 1] call mothershipshots_fnc_heliCheck; } forEach _others;
    ["check", "car", "in the vehicle park", "height", (getPosASL _car) select 2, "damage", damage _car] call mothershipshots_fnc_log;
    ["check", "truck", "in the hangar", "height", (getPosASL _truck) select 2, "damage", damage _truck] call mothershipshots_fnc_log;

    // push the truck forward: through the hangar, up the ramp, onto the deck. Only its speed over the ground is set, it has to climb by itself
    private _until = time + 40;
    private _next = time;
    waitUntil {
        _truck setVelocity [0, 5, (velocity _truck) select 2];
        if ( time >= _next ) then {
            _next = time + 2;
            ["check", "truck", "driving", "forward", ((getPosASL _truck) select 1) - (_site select 1), "across", ((getPosASL _truck) select 0) - (_site select 0),
                "height", (getPosASL _truck) select 2] call mothershipshots_fnc_log;
        };
        ((getPosASL _truck) select 1) - (_site select 1) > -3 || { time > _until } || { !alive _truck }
    };
    _truck setVelocity [0, 0, 0];
    uiSleep 3;
    private _truckAt = [((getPosASL _truck) select 0) - (_site select 0), ((getPosASL _truck) select 1) - (_site select 1), (getPosASL _truck) select 2];
    ["check", "truck", "after the ramp", "at", _truckAt, "damage", damage _truck, "alive", alive _truck,
        "on deck", (_truckAt select 1) > -7.5 && { abs ((_truckAt select 2) - DECK) < 0.5 }] call mothershipshots_fnc_log;
    { if ( (_x select 1) != player ) then { (_x select 1) enableSimulation false; }; } forEach _people;

    private _cam = "camera" camCreate (ASLToAGL ([_site, [55, 95, 35]] call mothershipshots_fnc_at));
    _cam cameraEffect ["internal", "back"];
    uiSleep 2;  // let the textures stream in

    // [file, the ship's middle, camera, target (both in the ship's plans), fov]
    private _shots = [
        ["ship_bow_quarter",   _site, [55, 95, 35],     [0, 0, 7]],
        ["ship_stern_quarter", _site, [-55, -100, 30],  [0, -10, 10]],
        ["ship_side",          _site, [130, 0, 10],     [0, 0, 6]],
        ["ship_top",           _site, [0, -1, 160],     [0, 0, 7]],
        ["ship_pad",           _site, [22, 60, 22],     [0, 27, 6]],
        ["ship_ramp_top",      _site, [7, 12, 13],      [-7, -18, 5]],
        ["ship_gate",          _site, [14, -82, 7],     [0, -54, 3]],
        ["ship_bow_low",       _site, [32, 88, 4],      [0, 42, 4]],
        ["ship_stern_low",     _site, [-28, -86, 4],    [0, -48, 4]],
        ["ship_front",         _site, [3, 100, 3],      [0, 50, 4]],
        ["ship_stern_top",     _site, [0, -80, 45],     [0, -45, 8], 0.5],
        ["ship_block",         _site, [-13, -6, 14],    [0, -30, 11]],
        ["ship_mess",          _site, [-7.5, -43, 8.5], [5, -29, 7.7]],
        ["ship_stairs",        _site, [2.5, -30.5, 8.7], [8, -38, 8]],
        ["ship_common",        _site, [-7.5, -43, 11.5], [6, -30, 10.7]],
        ["ship_bridge",        _site, [-6, -39, 17.5],  [3, -29, 16.9]],
        ["ship_bridge_view",   _site, [0, -35, 17.2],   [0, 30, 6]],
        ["ship_roof",          _site, [8, -45.5, 17.5], [-4, -38, 16.5]],
        ["ship_side_ramp",     _site, [34, -56, 7],     [12, -37.5, 2]],
        ["ship_side_low",      _site, [120, -5, 3],     [0, -5, 8], 0.4],
        ["ship_walkway",       _site, [9.2, -27, 11],   [10.4, 12, 8.6]],
        ["ship_hangar",        _site, [2, -50, 4.2],    [-3, -15, 4], 0.9],
        ["ship_hangar_ramp",   _site, [3, -38, 4],      [-7, -15, 4]],
        ["ship_hangar_stair",  _site, [1, -24, 4],      [8.75, -33, 4]],
        ["ship_corridor",      _site, [0, -12, 4],      [0, 12.5, 3]],
        ["ship_storage",       _site, [-8.5, -6, 4.2],  [-3, 2, 3]],
        ["ship_quarters",      _site, [8.5, 11.5, 4.2], [3, 4, 3]],
        ["ship_room",          _site, [6, 16, 3.5],     [-3, 35, 3.3]]
    ];
    {
        _x params ["_name", "_middle"];
        _shots pushBack [_name, _middle, [22, 60, 22], [0, 27, 5]];
    } forEach _others;
    _shots pushBack ["bow_hold_inside", (_others select 2) select 1, [7.5, 16.5, 4], [0, 30.5, 3.5]];
    {
        _x params ["_file", "_middle", "_from", "_to", ["_fov", 0.75]];
        _cam camSetPos (ASLToAGL ([_middle, _from] call mothershipshots_fnc_at));
        _cam camSetTarget (ASLToAGL ([_middle, _to] call mothershipshots_fnc_at));
        _cam camSetFov _fov;
        _cam camCommit 0;
        uiSleep 0.5;
        [_file] call mothershipshots_fnc_shot;
    } forEach _shots;

    _cam cameraEffect ["terminate", "back"];
    camDestroy _cam;
    { deleteVehicle (_x select 3); deleteVehicle (_x select 2); } forEach _others;
    { if ( (_x select 1) != player ) then { deleteVehicle (_x select 1); }; } forEach _people;
    { deleteVehicle _x; } forEach [_heli, _car, _truck, _ship];

    ["done", "true"] call mothershipshots_fnc_log;
    // flag for init3DEN.sqf: the editor quits the game once the preview has ended
    uiNamespace setVariable ["mothershipshots_done", true];
    endMission "END1";
    uiSleep 10;
    forceEnd;
};
