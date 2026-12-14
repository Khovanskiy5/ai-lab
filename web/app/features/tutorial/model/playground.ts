const hundred = 100;
const sample = [
    { word: "дома", weight: 40 },
    { word: "рядом", weight: 25 },
    { word: "здесь", weight: 16 },
    { word: "там", weight: 10 },
    { word: "справа", weight: 6 },
    { word: "слева", weight: 3 },
];
const portions = sample.map(({ weight }) => weight);
interface Selection {
    rows: { word: string; weight: number; reason: string; cumulative: number }[];
    pool: number;
    mass: number;
    count: number;
    threshold: number;
}

interface Limits {
    count: number;
    total: number;
    minimum: number;
}

function sum(values: number[]): number {
    return values.reduce((a, b) => a + b, 0);
}

export function filter(limits: Limits): Selection {
    const pool = sum(portions.slice(0, limits.count || portions.length));
    const best = Math.max(...portions);
    const rows = sample.map(({ word, weight }, index) => {
        const before = sum(portions.slice(0, index));
        let reason = "";
        if (before >= pool) {
            reason = "Top-K";
        } else if (index > 0 && before * hundred >= pool * limits.total) {
            reason = "Top-P";
        } else if (weight * hundred < best * limits.minimum) {
            reason = "Min-P";
        }
        return { word, weight, reason, cumulative: (before + weight) / pool };
    });
    const kept = rows.filter((row) => !row.reason);
    const mass = sum(kept.map((row) => row.weight));
    return { rows, pool, mass, count: kept.length, threshold: (best * limits.minimum) / pool };
}

// Численно интегрируем плотность нормального распределения на отрезке от 0 до x.
function normal(x: number): number {
    const intervals = 80;
    const step = x / intervals;
    const odd = 4;
    const divisor = 3;
    let area = 1 + Math.exp((-x * x) / 2);
    for (let i = 1; i < intervals; i += 1) {
        area += (i % 2 === 0 ? 2 : odd) * Math.exp(-((i * step) ** 2) / 2);
    }
    const half = 0.5;
    return half + (area * step) / (divisor * Math.sqrt(2 * Math.PI));
}

export const curves = [
    {
        name: "ReLU",
        formula: "max(0, x)",
        explanation: "Отрицательные числа обнуляются. Положительные не меняются.",
        evaluate: (x: number): number => Math.max(0, x),
    },
    {
        name: "GELU",
        formula: "x × Φ(x)",
        explanation: "Φ(x) — доля стандартного нормального распределения левее x. При нуле это ½.",
        evaluate: (x: number): number => x * normal(x),
    },
    {
        name: "SiLU",
        formula: "x / (1 + e⁻ˣ)",
        explanation: "Плавно ослабляет отрицательные числа. Эту функцию использует и Qwen.",
        evaluate: (x: number): number => x / (1 + Math.exp(-x)),
    },
    {
        name: "Tanh",
        formula: "(eˣ − e⁻ˣ) / (eˣ + e⁻ˣ)",
        explanation: "Сохраняет знак. Даже очень большие по модулю числа остаются между −1 и 1.",
        evaluate: Math.tanh,
    },
];
