function example(name: string, title: string): { name: string; title: string; prompt: string } {
    return { name, title, prompt: `const ${name} = (a, b) => a` };
}

export const examples = [
    example("add", "Сложение"),
    example("subtract", "Вычитание"),
    example("multiply", "Умножение"),
] as const;
