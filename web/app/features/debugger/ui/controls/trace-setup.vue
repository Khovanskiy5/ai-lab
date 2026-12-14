<script setup lang="ts">
import { useId } from "vue";

import TermHint from "../../../tutorial/ui/term-hint.vue";
import { examples } from "../../model/examples";
import { session } from "../../model/session";
import WatchPanel from "../inspector/watch-panel.vue";
import TransferSettings from "./transfer-settings.vue";

const {
    mode,
    points,
    trace_mode: tracing,
    prompt,
    start,
    limit,
    delay,
    disabled_layer: disabled,
    disabled_head: masked,
    head_count: heads,
    layer_count: layers,
    auto,
    inventory,
    reference,
    watch_config: config,
    neurons,
    run,
    inspect,
} = session();
const id = useId();
function clear(): void {
    points.value = [];
}
function launch(): void {
    start(false);
}
function reset(): void {
    masked.value = 0;
}
function show(target: { offset: number; layer: number }): void {
    inspect(target.offset, target.layer);
}
</script>
<template>
    <p v-if="mode === 0 && points.length">
        Установлены точки останова: {{ points.join(", ") }}.
        <button type="button" class="link" @click="clear">Снять все</button>
    </p>
    <section :hidden="!tracing" class="setup">
        <div class="row between">
            <label :for="id"><b>Начало кода или текста</b></label>
            <div class="row links examples" role="group" aria-label="Примеры JavaScript">
                <button
                    v-for="example in examples"
                    :key="example.prompt"
                    type="button"
                    :aria-pressed="prompt === example.prompt"
                    @click="() => (prompt = example.prompt)"
                >
                    {{ example.title }}
                </button>
            </div>
        </div>
        <textarea
            :id="id"
            v-model="prompt"
            maxlength="400"
            spellcheck="false"
            autocapitalize="off"
            @keydown.ctrl.enter="launch"
        />
        <div class="row">
            <label
                >Добавить фрагментов
                <select v-model="limit">
                    <option v-for="i in [1, 3, 5, 10, 16, 32]" :key="i" :value="i">
                        {{ i }}
                    </option>
                </select></label
            >
            <TermHint name="token" />
            <label v-if="mode !== 0"
                >Пауза между шагами
                <select v-model="delay">
                    <option v-for="i in [0, 80, 250, 500, 1000]" :key="i" :value="i">
                        {{ i ? `${i} мс` : "Нет" }}
                    </option>
                </select></label
            >
            <label v-if="mode !== 0 || disabled"
                >Слой для опыта
                <select v-model="disabled" @change="reset">
                    <option :value="0">Без изменений</option>
                    <option v-for="i in layers" :key="i" :value="i">
                        {{ `Слой ${i}` }}
                    </option>
                </select></label
            >
            <select v-if="disabled" v-model="masked" aria-label="Что отключить">
                <option :value="0">Убрать весь слой</option>
                <option v-for="i in heads" :key="i" :value="i">
                    {{ `Убрать голову ${i}` }}
                </option>
            </select>
            <TermHint v-if="mode !== 0 || disabled" name="change" />
            <label><input v-model="auto" type="checkbox" /> Запускать после изменения текста</label>
        </div>
        <WatchPanel
            v-if="mode === 1 && Boolean(inventory)"
            v-model="config"
            :count="layers"
            :neurons="neurons"
            :run="run"
            :disabled="disabled"
            @inspect="show"
        />
        <TransferSettings v-if="reference && mode === 1" :reference="reference" />
    </section>
</template>
<style scoped>
.examples {
    column-gap: 1rem;
    font-size: 0.875rem;
}
.setup textarea {
    font: 1rem/1.5 var(--font-mono);
}
.setup .row > label {
    display: inline-flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.375rem;
}
.setup .row > label:has(input[type="checkbox"]) {
    flex-wrap: nowrap;
}
</style>
