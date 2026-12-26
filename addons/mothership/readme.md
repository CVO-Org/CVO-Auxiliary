# Mothership

An old merchant ship, 107 x 22 m, as a mobile base: a static object with a helipad in the bow, a vehicle hangar with a stern ramp and a side ramp, a ramp from the hangar up to the open deck, a bridge block with rooms and a few rooms in the hull.

**Work in progress:** the ship is a blockout in flat colours. Crane, boat davits, the sliding cover over the helipad, Eden attributes and textures are still to come.

## Placing it
Editor: category `Structures`, subcategory `Mothership`. One object is placed, the other parts of the ship follow it. Every bow is its own ship in the list for now:

| Class | Bow |
|---|---|
| `cvo_mothership_ship` | helipad 2.5 m below the deck (a Mi-8 fits) |
| `cvo_mothership_ship_well20` | helipad 2.0 m below the deck |
| `cvo_mothership_ship_flat` | helipad on the deck |
| `cvo_mothership_ship_hold` | hold down to the hangar's floor, for small helicopters |

The object's origin is on the waterline: place it at sea with its height at 0 (ASL), or next to a pier.

By script, on the server:
```sqf
private _ship = createVehicle [ "cvo_mothership_ship", [0, 0, 0], [], 0, "CAN_COLLIDE" ];
_ship setPosASL [ 2000, 3000, 0 ];
_ship setDir 90;
[_ship] call cvo_mothership_fnc_assemble;   // after every move: brings the other parts along
```

## Ramps
Both ramps fold down from their gate at the hangar's floor. On the server:
```sqf
[_ship, "stern", 0] call cvo_mothership_fnc_ramp;     // level with the hangar's floor
[_ship, "side", -19] call cvo_mothership_fnc_ramp;    // down to the water or a low pier
[_ship, "stern", 90] call cvo_mothership_fnc_ramp;    // closed
```

## Changing the model
The models are made by a script, never edit `data\` by hand:
```powershell
python tools/models/mothership.py
```
```powershell
python tools/models/check_p3d.py addons/mothership/data/*.p3d --root cvo\cvo=.
```
`tools\models\preview.py` draws the ship without the game (needs Pillow), `tools\mothershipshots.ps1` runs the mission `.hemtt\missions\mothershipshots.Stratis`, which checks the ship in the game and takes pictures.
