#include "..\script_component.hpp"

/*
* Author: Zorn
* Sets one of the ship's two ramps: the one at the stern or the one in the starboard side.
* Both fold down from their gate at the hangar's floor. Run it on the server: only there the ship knows its parts.
* The ramp moves for everyone.
*
* Arguments:
* 0: The ship (its placed part) <OBJECT>
* 1: Which ramp: "stern" or "side" <STRING> (default: "stern")
* 2: Its angle in degrees above level <NUMBER> (default: 0)
*    90 is closed, 0 is level with the hangar's floor, below 0 it leads down to a low pier or to the water.
*    Limited to what the ramp can do (the part's config, cvo_mothership_rampAngles[]): the side ramp is closed
*    a little below 90, where it leans on the hull.
* 3: At once, without moving there <BOOL> (default: false)
*
* Return Value:
* The ramp exists <BOOL>
*
* Example:
* [_ship, "side", -19] call cvo_mothership_fnc_ramp;
*
* Public: Yes
*/

params [ ["_ship", objNull, [objNull]], ["_ramp", "stern", [""]], ["_angle", 0, [0]], ["_instant", false, [false]] ];

private _source = "ramp_" + toLowerANSI _ramp;

// the part that has this ramp
private _parts = [_ship] + ( _ship getVariable [ QGVAR(parts), [] ] );
private _index = _parts findIf { _source in getArray ( configOf _x >> QGVAR(ramps) ) };

if ( _index < 0 ) exitWith { false };

private _part  = _parts select _index;
private _ramps = getArray ( configOf _part >> QGVAR(ramps) );

// the ramp's angles at phase 0 (closed) and phase 1 (lowest)
( getArray ( configOf _part >> QGVAR(rampAngles) ) select ( _ramps find _source ) ) params ["_up", "_down"];

_angle = _down max ( _angle min _up );
_part animateSource [ _source, ( _up - _angle ) / ( _up - _down ), _instant ];

true
