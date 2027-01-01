import { mock } from "bun:test";
import { GlobalRegistrator } from "@happy-dom/global-registrator";

import { native } from "./native";
import { navigation } from "./navigation";

// Kept for tests of server code: the browser versions drop the Cookie header.
native.Request = Request;
native.Response = Response;
native.Headers = Headers;

// A base URL lets components with relative links and images render.
GlobalRegistrator.register({ url: "http://localhost:3000" });

mock.module("next/navigation", () => ({
  useRouter: () => ({
    push: navigation.push,
    replace: navigation.replace,
    refresh: () => {},
  }),
  usePathname: () => navigation.pathname,
  useParams: () => navigation.params,
}));
