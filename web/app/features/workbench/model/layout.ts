export const profiles = {
    learn: "Новичок",
    research: "Исследователь",
    expert: "Эксперт",
} as const;
export type Profile = keyof typeof profiles;
export type Panel = "tree" | "inspector" | "dock";
export interface Layout {
    profile: Profile;
    tree: number;
    inspector: number;
    dock: number;
    panels: Panel[];
}
export const limits = {
    tree: { min: 190, max: 360, label: "Структура" },
    inspector: { min: 330, max: 640, label: "Инспектор" },
    dock: { min: 100, max: 420, label: "Нижняя панель" },
};
export const areas = ["tree", "inspector", "dock"] as const;
const key = "trace.layout.v1";
const wide = 500;
const regular = 428;
export function defaults(profile: Profile): Layout {
    const panels: Panel[] = profile === "learn" ? ["inspector"] : [...areas];
    return {
        profile,
        panels,
        tree: 224,
        inspector: profile === "expert" ? wide : regular,
        dock: 156,
    };
}
export function clamp(panel: Panel, size: number): number {
    const { min, max } = limits[panel];
    return Math.max(min, Math.min(max, Math.round(size)));
}
function valid(value: unknown): value is Profile {
    return typeof value === "string" && Object.hasOwn(profiles, value);
}
export function parse(text: string | null): Layout {
    const fallback = defaults("research");
    try {
        const raw: unknown = JSON.parse(text ?? "null");
        if (typeof raw !== "object" || raw === null || !("profile" in raw) || !valid(raw.profile)) {
            return fallback;
        }
        return sizes(raw, defaults(raw.profile));
    } catch {
        return fallback;
    }
}
function sizes(raw: object, layout: Layout): Layout {
    for (const panel of areas) {
        const size: unknown = Reflect.get(raw, panel);
        if (typeof size === "number" && Number.isFinite(size)) {
            layout[panel] = clamp(panel, size);
        }
    }
    if ("panels" in raw && Array.isArray(raw.panels)) {
        const list: unknown[] = raw.panels;
        layout.panels = areas.filter((name) => list.includes(name));
    }
    return layout;
}
export function load(): Layout {
    try {
        return parse(localStorage.getItem(key));
    } catch {
        return defaults("research");
    }
}
export function save(layout: Layout): void {
    try {
        localStorage.setItem(key, JSON.stringify(layout));
    } catch {
        // В приватном окне раскладка остаётся в памяти вкладки.
        return;
    }
}
