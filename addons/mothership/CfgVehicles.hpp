class CfgVehicles {
    class Static;

    // The ship is 107 m long. The game's collision gets unreliable for one model of that size, so it is three models of 25 to 42 m
    // (tools\models\mothership.py makes them, and data\sections.hpp).
    class GVAR(section): Static {
        scope = 1;
        scopeCurator = 0;
        side = 3;                       // Static has side 4, and Zeus only lists empty objects with side 3
        author = ECSTRING(main,author);
        displayName = CSTRING(part);
        simulation = "house";
        destrType = "DestructNo";
        mapSize = 50;
        editorCategory = "EdCat_Structures";
        editorSubcategory = QUOTE(ADDON);

        class EventHandlers {
            init = QUOTE((_this select 0) setFeatureType 2);        // drawn as far as the terrain, not only as far as objects
        };
    };
    #include "data\sections.hpp"

    // The object to place: the fore section, which brings the others along (functions\fn_assemble.sqf).
    // The bows can be exchanged, they all meet the hull in the same way. For now every bow is its own ship in the editor's list;
    // an attribute of the ship is to pick it later.
    class GVAR(ship): GVAR(fore) {
        scope = 2;
        scopeCurator = 2;
        displayName = CSTRING(ship_well25);
        GVAR(parts)[] = MOTHERSHIP_PARTS(bow_well25);

        class EventHandlers {
            init                      = QUOTE((_this select 0) setFeatureType 2; [_this select 0] call FUNC(assemble));
            deleted                   = QUOTE([ARR_2(_this select 0,true)] call FUNC(assemble));
            dragged3DEN               = QUOTE([_this select 0] call FUNC(assemble));
            attributesChanged3DEN     = QUOTE([_this select 0] call FUNC(assemble));
            registeredToWorld3DEN     = QUOTE([_this select 0] call FUNC(assemble));
            unregisteredFromWorld3DEN = QUOTE([ARR_2(_this select 0,true)] call FUNC(assemble));
        };
    };
    class GVAR(ship_well20): GVAR(ship) {
        displayName = CSTRING(ship_well20);
        GVAR(parts)[] = MOTHERSHIP_PARTS(bow_well20);
    };
    class GVAR(ship_flat): GVAR(ship) {
        displayName = CSTRING(ship_flat);
        GVAR(parts)[] = MOTHERSHIP_PARTS(bow_flat);
    };
    class GVAR(ship_hold): GVAR(ship) {
        displayName = CSTRING(ship_hold);
        GVAR(parts)[] = MOTHERSHIP_PARTS(bow_hold);
    };
};
