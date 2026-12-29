import { notify } from './notify.mjs';
await notify(process.argv.slice(2).join(' '));
