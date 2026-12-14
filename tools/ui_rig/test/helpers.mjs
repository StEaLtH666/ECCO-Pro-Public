// Shared helpers of the rig tests. Browser tests start ONE headless Chrome (its own throw-away profile under TEMP, closed afterwards).
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';
import { Rig } from '../lib/harness.mjs';

export const REPO = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
export const scratch = () => join(process.env.TEMP || tmpdir(), 'ui_rig_test');
export const startRig = () => Rig.start({ scratch: scratch() });
export const STRIP_FILE = join(REPO, 'frontend', 'ecco-status-strip-card', 'ecco-status-strip-card.js');
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
