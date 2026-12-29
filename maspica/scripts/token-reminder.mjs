import { notify } from './notify.mjs';
// IG_TOKEN_ISSUED_AT: repository variable, e.g. 2027-01-03 (date the token was generated). Tokens last 60 days.
const issued = Date.parse(process.env.IG_TOKEN_ISSUED_AT ?? '');
if (Number.isNaN(issued)) { await notify('maspica: IG_TOKEN_ISSUED_AT（トークン発行日）が未設定です。GitHubのVariablesに YYYY-MM-DD で登録してください'); process.exit(0); }
const days = Math.floor((Date.now() - issued) / 86400e3);
console.log(`token age: ${days} days`);
if (days >= 45) await notify(`maspica: Instagramトークンの発行から${days}日です（有効は約60日）。再発行してGitHub Secretsを更新してください。`);
