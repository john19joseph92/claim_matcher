import tseslint from "typescript-eslint";

export default [
  { ignores: ["../frontend/node_modules/**", "../frontend/dist/**"] },
  ...tseslint.configs.recommended.map((config) => ({
    ...config,
    files: [".build/frontend-lint/**/*.ts"],
  })),
];
