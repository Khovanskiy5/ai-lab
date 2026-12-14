<script setup lang="ts">
import ThemeSwitch from "../../workbench/ui/theme-switch.vue";
import DemoWorkspace from "./demo-workspace.vue";
</script>
<template>
    <header class="row between">
        <b>Лаборатория ИИ <span> / демоверсия</span></b>
        <ThemeSwitch />
    </header>
    <main>
        <div class="row intro">
            <div>
                <h1>Как Qwen дописывает код</h1>
                <p>
                    Здесь можно сравнить три записи вычислений <b>Qwen2.5-0.5B</b>. Модель в
                    браузере не запускается.
                </p>
            </div>
            <a href="https://github.com/Khovanskiy5/ai-lab">Исходный код на GitHub</a>
        </div>
        <DemoWorkspace />
    </main>
</template>
<style scoped>
header {
    background: var(--color-terminal);
    color: var(--color-terminal-ink);
    padding: 0.375rem 1rem;
}
header span {
    color: var(--color-path);
    font: 0.875rem var(--font-mono);
}
.intro {
    padding-block: 1.25rem;
    gap: 1rem 2rem;
}
.intro > div:first-child {
    flex: 1 1 36rem;
}
p {
    margin: 0.5rem 0 0;
    font-size: 1rem;
}
</style>
