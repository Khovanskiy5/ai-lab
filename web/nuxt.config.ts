import type { NuxtConfig } from "@nuxt/schema";

export default {
    compatibilityDate: "2026-01-01",
    ssr: false,
    devtools: { enabled: false },
    telemetry: false,
    components: false,
    css: [
        "~/styles/tokens.css",
        "~/styles/controls.css",
        "~/styles/base.css",
        "~/styles/debugger.css",
    ],
    app: {
        head: { htmlAttrs: { lang: "ru" }, title: "Лаборатория ИИ · Отладчик Qwen" },
    },
} satisfies NuxtConfig;
