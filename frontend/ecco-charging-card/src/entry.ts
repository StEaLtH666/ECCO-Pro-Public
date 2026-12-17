// The bundle's entry point: the card, with the session kit's Free Power panel plugged into the master slot. The card module itself keeps
// no kit import (its own tests run without one); this file is what `build.mjs` bundles and what Home Assistant loads.
import { EccoChargingCard } from "./ecco-charging-card.ts";
import { FreePowerKitSlot } from "./freePowerKit.ts";

// one slot object per card element: the controller holds the page state (the open End and restore tap, the staged sliders)
EccoChargingCard.defaultSlot = () => new FreePowerKitSlot();

export { EccoChargingCard };
