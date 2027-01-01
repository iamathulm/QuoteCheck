import { mock } from "bun:test";

export const navigation = {
  pathname: "/",
  params: {} as Record<string, string>,
  push: mock<(to: string) => void>(() => {}),
  replace: mock<(to: string) => void>(() => {}),
};
