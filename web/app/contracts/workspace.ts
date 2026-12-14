export const screens = [
    { title: "Разобраться", slug: "intro" },
    { title: "Пошаговая отладка", slug: "debug" },
    { title: "Слои × токены", slug: "grid" },
    { title: "Как учится модель", slug: "learning" },
    { title: "Параметры и опыты", slug: "parameters" },
    { title: "Геометрия мышления", slug: "geometry" },
    { title: "Контекст и причинность", slug: "context" },
    { title: "Нейроны и признаки", slug: "features" },
    { title: "Генерация и память", slug: "generation" },
    { title: "Собственный трансформер", slug: "builder" },
    { title: "Граф модели", slug: "network" },
    { title: "Почему этот ответ?", slug: "circuits" },
    { title: "Знания и ошибки", slug: "facts" },
    { title: "Профилирование и точность", slug: "profiling" },
    { title: "Словарь", slug: "glossary" },
] as const;

type Slug = (typeof screens)[number]["slug"];
export const studies = [
    "context",
    "features",
    "generation",
    "builder",
    "circuits",
    "facts",
    "profiling",
] as const;
export type Study = (typeof studies)[number];
export interface StudyRequest {
    kind: "study";
    name: Study;
    options: Record<string, unknown>;
}
export interface StudyResponse {
    type: "lab";
    kind: "study";
    data: { name: Study; output: unknown };
}

export function resolve(slug: string | null): number {
    const target = slug === "compare" || slug === "overfit" ? "parameters" : slug;
    return Math.max(
        0,
        screens.findIndex((screen) => screen.slug === target),
    );
}

function modes(...slugs: Slug[]): number[] {
    return slugs.map(resolve);
}

export const sections = [
    { title: "Учебник", modes: modes("intro", "learning") },
    { title: "Отладчик", modes: modes("debug", "network", "grid") },
    {
        title: "Эксперименты",
        modes: modes(
            "circuits",
            "parameters",
            "geometry",
            "context",
            "features",
            "generation",
            "facts",
            "profiling",
        ),
    },
    { title: "Конструктор", modes: modes("builder") },
    { title: "Словарь", modes: modes("glossary") },
];

export function section(mode: number): number {
    return sections.findIndex((entry) => entry.modes.includes(mode));
}

export function panel(mode: number): Study | undefined {
    return studies.find((name) => name === screens[mode]?.slug);
}

export interface PanelProps {
    /** Подключение к модели готово. */
    ready: boolean;
    /** Идёт расчёт. */
    pending: boolean;
    /** Панель видна и может отправлять запросы. */
    active: boolean;
    /** Последний ответ именно этой панели. */
    signal?: unknown;
}
export interface PanelEvents {
    request: [options: Record<string, unknown>];
}
