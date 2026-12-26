// Ship shots: start the preview by itself, and close the game once the shots are done.
// The same chain as autotest.VR\init3DEN.sqf, with its own flags.
// To look around after a run instead of quitting, from the debug console:  uiNamespace setVariable ["mothershipshots_keepOpen", true];

// once per game session: init3DEN.sqf runs again when the preview returns to the editor
if ( uiNamespace getVariable ["mothershipshots_started", false] ) exitWith {};
uiNamespace setVariable ["mothershipshots_started", true];

// back in the editor after the shots: close the editor, and let the main menu quit the game
add3DENEventHandler ["OnMissionPreviewEnd", {
    if !( uiNamespace getVariable ["mothershipshots_done", false] ) exitWith {};
    if ( uiNamespace getVariable ["mothershipshots_keepOpen", false] ) exitWith {
        diag_log text "[cvo_mothership][mothershipshots] keepOpen set - the game stays open";
    };

    [] spawn {
        uiSleep 1;

        // BIS_fnc_shutdown clicks the main menu's exit button - only works with the main menu on top
        ( findDisplay 0 ) displayAddEventHandler ["ChildDestroyed", {
            params ["_display", "_child", "_exitCode"];
            if ( ctrlIDD _child isNotEqualTo 313 ) exitWith {};
            diag_log text "[cvo_mothership][mothershipshots] editor closed - quitting the game";
            call BIS_fnc_shutdown;
        }];

        diag_log text "[cvo_mothership][mothershipshots] shots done - closing the editor";
        ( findDisplay 313 ) closeDisplay 2;
    };
}];

// start the preview a few seconds after the editor is up, so loading can catch up
[] spawn {
    waitUntil { !isNull findDisplay 313 };
    uiSleep 3;
    if !( is3DEN ) exitWith { diag_log text "[cvo_mothership][mothershipshots] the editor closed before the preview could start"; };
    diag_log text "[cvo_mothership][mothershipshots] starting the preview";
    do3DENAction "MissionPreview";
};
