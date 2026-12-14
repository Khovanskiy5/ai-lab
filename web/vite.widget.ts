import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

// Общие стили отладчика не должны менять поиск, кнопки и шапку внешней страницы.
export default defineConfig({
    publicDir: false,
    plugins: [vue()],
    define: { "process.env.NODE_ENV": JSON.stringify("production") },
    css: {
        postcss: {
            plugins: [
                {
                    postcssPlugin: "trace-workspace",
                    Once(sheet) {
                        if (!sheet.source?.input.file?.includes("/app/styles/")) return;
                        sheet.walkRules((rule) => {
                            rule.selectors = rule.selectors.map((selector) =>
                                selector === "body"
                                    ? ":where(#trace-app)"
                                    : `:where(#trace-app) ${selector}`,
                            );
                        });
                    },
                },
            ],
        },
    },
    build: {
        lib: { entry: "app/widget.ts", formats: ["es"], fileName: "trace", cssFileName: "trace" },
    },
});
