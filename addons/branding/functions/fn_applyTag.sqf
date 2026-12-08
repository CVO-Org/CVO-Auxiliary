#include "../script_component.hpp"

/*
* Author: Zorn
* Marks the player's profile as a CVO member while the CVO squad XML (Arma 3 Units id 183649) is loaded.
*
* Sets the profile variable "CVO-Member" to the current systemTimeUTC on every mission start,
* so other mods can tell a current member from one whose last visit is long ago
* (Immersive Cigs propaganda accepts dates up to 180 days old).
* Also deletes the old "CVO-Tagging" flag, which was never cleared once set.
*
* Arguments:
* None
*
* Return Value:
* None
*
* Example:
* call cvo_branding_fnc_applyTag
*
* Public: No
*/

if (!hasInterface) exitWith {};

private _squadParams = squadParams player;
if (_squadParams isEqualTo [] || { _squadParams select 3 isNotEqualTo "183649" }) exitWith {};

profileNamespace setVariable ["CVO-Member", systemTimeUTC];
profileNamespace setVariable ["CVO-Tagging", nil];
saveProfileNamespace;
