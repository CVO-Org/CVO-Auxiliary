#include "..\script_component.hpp"

/*
* Author: Zorn
* Puts the other parts of a ship next to the placed one. The placed part (the fore section) is the ship object that is put
* into the editor or created by script; its config lists the others in cvo_mothership_parts[] as {class, metres forward}.
*
* In a mission the server creates the parts as normal objects, so helicopters and vehicles collide with them.
* In the editor they are local previews that follow the placed part.
* Call it again after moving the ship: it only moves the parts it already has.
*
* Arguments:
* 0: The ship (its placed part) <OBJECT>
* 1: Only remove the other parts <BOOL> (default: false)
* 2: Place them once more a moment later, for a ship that is turned right after its creation <BOOL> (default: true)
*
* Return Value:
* None
*
* Example:
* [_ship] call cvo_mothership_fnc_assemble;
*
* Public: Yes
*/

params [ ["_ship", objNull, [objNull]], ["_remove", false, [false]], ["_again", true, [false]] ];

if ( isNull _ship ) exitWith {};

private _parts = _ship getVariable [ QGVAR(parts), [] ];

if ( _remove ) exitWith {
    deleteVehicle _parts;
    _ship setVariable [ QGVAR(parts), [] ];
};

if ( !is3DEN && { !isServer } ) exitWith {};

// [class, where in the placed section's model space]. config: {class, metres forward}
private _layout = getArray ( configOf _ship >> QGVAR(parts) ) apply { [ _x select 0, [0, _x select 1, 0] ] };

// create the parts, also when one of them got lost
if ( _parts isEqualTo [] || { ( _parts findIf { isNull _x } ) > -1 } ) then {
    deleteVehicle _parts;

    _parts = _layout apply {
        _x params ["_class"];

        if ( is3DEN ) then {
            createSimpleObject [ _class, getPosWorld _ship, true ]
        } else {
            createVehicle [ _class, [0, 0, 0], [], 0, "CAN_COLLIDE" ]
        }
    };

    _ship setVariable [ QGVAR(parts), _parts ];
};

// put them in line with the placed part
{
    ( _layout select _forEachIndex ) params ["", "_offset"];

    _x setPosWorld ( _ship modelToWorldWorld _offset );
    _x setVectorDirAndUp [ vectorDir _ship, vectorUp _ship ];
} forEach _parts;

if ( _again && { !is3DEN } ) then {
    [ FUNC(assemble), [_ship, false, false], 1 ] call CBA_fnc_waitAndExecute;
};
