<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef, watch } from "vue";

import { resolve } from "../../../contracts/workspace";
import { type Focus } from "../../debugger/model/attention";
import { examples } from "../../debugger/model/examples";
import { viewer } from "../../debugger/model/viewer";
import ModelRoute from "../../debugger/ui/network/model-route.vue";
import PassGrid from "../../debugger/ui/pass-grid.vue";
import FirstChoice from "../../tutorial/ui/first-choice.vue";
import { decode } from "../model/recording";
import DemoLayer from "./demo-layer.vue";

const {
    mode,
    prompt,
    run,
    vocab,
    inspect,
    selected_pass: offset,
    selected_layer: layer,
    layer_count: count,
} = viewer();
const grid = resolve("grid");
const source = computed(
    () => examples.find((entry) => entry.prompt === prompt.value) ?? examples[0],
);
const failure = ref(false);
const retry = ref(0);
const focus = ref<Focus>();
const detail = useTemplateRef<HTMLElement>("detail");
const dictionary = 151936;
vocab.value = dictionary;
function reload(): void {
    retry.value++;
}
watch(
    [source, retry],
    async ([example], _, cleanup) => {
        if (run.value?.prompt === prompt.value) {
            return;
        }
        const controller = new AbortController();
        const { signal } = controller;
        cleanup(() => {
            controller.abort();
        });
        failure.value = false;
        run.value = undefined;
        try {
            const response = await fetch(`./recordings/${example.name}.json`, { signal });
            if (!response.ok) {
                throw new Error("Запись недоступна.");
            }
            const payload: unknown = await response.json();
            signal.throwIfAborted();
            run.value = decode(payload, prompt.value);
        } catch {
            if (!signal.aborted) {
                failure.value = true;
            }
        }
    },
    { immediate: true },
);
function reveal(): void {
    void nextTick(() => {
        detail.value?.focus({ preventScroll: true });
        detail.value?.scrollIntoView({ block: "nearest" });
    });
}
function show(target: { offset: number; layer: number }): void {
    focus.value = undefined;
    inspect(target.offset, target.layer);
    reveal();
}
function expand(index: number): void {
    show({ offset: offset.value, layer: index });
}
function token(index: number): void {
    focus.value = { side: "token", index };
    reveal();
}
</script>
<template>
    <section>
        <div class="row between">
            <h2>Как имя функции меняет прогноз?</h2>
            <div class="row" role="group" aria-label="Примеры JavaScript">
                <button
                    v-for="entry in examples"
                    :key="entry.prompt"
                    type="button"
                    :aria-pressed="prompt === entry.prompt"
                    @click="() => (prompt = entry.prompt)"
                >
                    {{ entry.title }}
                </button>
            </div>
        </div>
        <div class="sentence">
            {{ prompt }}<mark v-if="run">{{ run.text }}</mark>
        </div>
        <p v-if="failure" role="alert">
            Не удалось открыть запись. <button type="button" @click="reload">Повторить</button>
        </p>
        <template v-else-if="run">
            <FirstChoice v-if="run.passes[0]" :pass="run.passes[0]" />
            <div class="row" role="group" aria-label="Выбор фрагмента">
                <button
                    v-for="(pass, i) in run.passes"
                    :key="i"
                    type="button"
                    :aria-pressed="offset === i"
                    @click="() => inspect(i, layer)"
                >
                    {{ i + 1 }} · {{ pass.target }}
                </button>
                <small>↵ — перевод строки. Смените пример, чтобы сравнить тот же слой.</small>
            </div>
        </template>
        <p v-else role="status">Загружаем запись…</p>
    </section>
    <div v-if="run" class="panels">
        <section v-if="mode === grid">
            <PassGrid :run="run" :count="count" :offset="offset" :layer="layer" @inspect="show" />
        </section>
        <ModelRoute v-else @expand="expand" @token="token" />
        <section ref="detail" tabindex="-1" aria-label="Разбор слоя">
            <DemoLayer v-model="focus" />
        </section>
    </div>
</template>
<style scoped>
.sentence {
    margin-block: 0.75rem;
    font: 1.125rem/1.5 var(--font-mono);
}
.panels {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 1rem;
    align-items: start;
}
@media (width <= 70rem) {
    .panels {
        grid-template-columns: minmax(0, 1fr);
        gap: 0;
    }
}
</style>
