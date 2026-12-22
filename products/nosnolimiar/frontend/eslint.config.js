import seed from "../../../seed/framework/frontend/eslint.config.js";

// `dist-portal` is the patients' bundle (vite.portal.config.ts), a build output like `dist`.
export default [{ ignores: ["dist-portal"] }, ...seed];
