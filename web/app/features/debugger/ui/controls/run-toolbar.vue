<script setup lang="ts">
import { onBeforeUnmount, onMounted } from "vue";

import TermHint from "../../../tutorial/ui/term-hint.vue";
import { session } from "../../model/session";

const {
    trace_mode: tracing,
    busy,
    ready,
    start,
    stopping,
    paused,
    replaying,
    cancel,
    control,
    status,
    active,
    run,
    cursor,
    layer_count: layers,
    toggle,
    selected_layer: layer,
} = session();
function modified(event: KeyboardEvent): boolean {
    return event.repeat || event.metaKey || event.ctrlKey || event.altKey;
}
function shortcut(event: KeyboardEvent): void {
    if (
        document.querySelector("dialog[open]") ||
        modified(event) ||
        (!tracing.value && !busy.value)
    ) {
        return;
    }
    if (!["F8", "F9", "F10"].includes(event.key)) {
        return;
    }
    event.preventDefault();
    if (event.key === "F9") {
        toggle(layer.value);
    } else {
        advance(event.key);
    }
}
function advance(key: string): void {
    if (!busy.value) {
        start(key === "F10");
    } else if (key === "F8") {
        pause();
    } else if (paused.value) {
        control("step");
    }
}
onMounted(() => {
    window.addEventListener("keydown", shortcut);
});
onBeforeUnmount(() => {
    window.removeEventListener("keydown", shortcut);
});
function pause(): void {
    if (replaying.value) {
        cancel();
        return;
    }
    control(paused.value ? "continue" : "pause");
}
function step(): void {
    control("step");
}
function finish(): void {
    control("layer");
}
function token(): void {
    control("token");
}
function stop(): void {
    control("stop");
}
function launch(): void {
    start(false);
}
function debug(): void {
    start(true);
}
</script>
<template>
    <section :hidden="!tracing && !busy" class="toolbar row">
        <template v-if="busy">
            <button type="button" class="primary" :disabled="stopping" @click="pause">
                {{ paused ? "▶ Продолжить" : "Ⅱ Пауза" }}
            </button>
            <button type="button" :disabled="!paused || stopping" @click="step">Шаг</button>
            <button type="button" :disabled="!paused || stopping" @click="finish">
                До конца слоя
            </button>
            <button type="button" :disabled="!paused || stopping" @click="token">
                До конца прохода
            </button>
            <button type="button" :disabled="stopping" @click="stop">■ Стоп</button>
        </template>
        <template v-else>
            <button type="button" class="primary" :disabled="!ready" @click="launch">
                ▶ Запустить
            </button>
            <button type="button" :disabled="!ready" @click="debug">Начать с паузы</button>
        </template>
        <TermHint name="pass" />
        <span class="status" role="status">{{ stopping ? "Остановка…" : status }}</span>
        <span v-if="busy && active"
            >Токен {{ run?.passes.length }}/{{ run?.limit }} · слой {{ cursor }}/{{ layers }}</span
        >
    </section>
</template>

<style scoped>
.toolbar[hidden] {
    display: none;
}
</style>
