"use client";

import { createContext, useContext } from "react";

import type { User } from "@/lib/types";

export const UserContext = createContext<User>({ name: "", role: "broker" });

export const useUser = () => useContext(UserContext);
