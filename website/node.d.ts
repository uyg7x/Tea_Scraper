// The one Node function the build uses, so no packages need installing.
declare module "node:fs" {
  export function writeFileSync(path: URL | string, data: string, encoding: "utf-8"): void;
}
