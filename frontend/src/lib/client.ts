// Web-specific binding of the platform-agnostic NarrativeFlowClient.
// Replace `FetchHttpAdapter` with `WxRequestHttpAdapter` for 微信小程序,
// or with a RN-friendly adapter for the future React Native app.
import { FetchHttpAdapter } from "@core/http";
import { NarrativeFlowClient } from "@core/api";

const baseUrl = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export const api = new NarrativeFlowClient(new FetchHttpAdapter(baseUrl));

export const DEFAULT_USER_ID = process.env.NEXT_PUBLIC_DEFAULT_USER_ID || "demo-user";
