<script setup lang="ts">
import { ref, shallowRef, watch } from "vue";

import type { PanelEvents, PanelProps } from "../../../contracts/workspace";
import { examples } from "../../debugger/model/examples";
import { session } from "../../debugger/model/session";
import TermHint from "../../tutorial/ui/term-hint.vue";
import { type Audit, type Pair, type Patch, result } from "../model/results";
import EffectGraph from "./effect-graph.vue";
import PairView from "./pair-view.vue";

const { ready: isReady, pending: isPending, signal, active: isActive } = defineProps<PanelProps>();
const emit = defineEmits<PanelEvents>();
const { layer_count: layers, run, prompt } = session();
const mode = ref<"audit" | "pair">("audit");
const left = ref(run.value?.prompt ?? prompt.value);
const right = ref(examples[1].prompt);
const first = ref("");
const second = ref("");
const layer = ref(0);
const audit = shallowRef<Audit>();
const pair = shallowRef<Pair>();
watch(
    () => signal,
    (reply) => {
        if (!result(reply)) {
            return;
        }
        if (reply.operation === "audit") {
            audit.value = reply;
        } else {
            pair.value = reply;
        }
    },
    { immediate: true },
);
function investigate(): void {
    mode.value = "audit";
}
function compare(): void {
    mode.value = "pair";
}
function copy(): void {
    left.value = run.value?.prompt ?? prompt.value;
}
function launch(): void {
    if (mode.value === "pair") {
        emit("request", { operation: "pair", a: left.value, b: right.value });
        return;
    }
    emit("request", {
        operation: "audit",
        a: left.value,
        first: first.value,
        second: second.value,
        layer: layer.value,
    });
}
function transfer(patch: Patch): void {
    const data = pair.value;
    if (data) {
        emit("request", { operation: "pair", a: data.a, b: data.b, ...patch });
    }
}
</script>
<template>
    <section>
        <div class="row between">
            <h2>Почему этот ответ?</h2>
            <div class="row">
                <button type="button" :aria-pressed="mode === 'audit'" @click="investigate">
                    Проверка гипотезы
                </button>
                <button type="button" :aria-pressed="mode === 'pair'" @click="compare">
                    Две фразы и карта внимания
                </button>
            </div>
        </div>
        <p>
            <template v-if="mode === 'audit'"
                >Нажмите «Исследовать ответ». По очереди отключим части модели и увидим, что сильнее
                всего изменило её выбор. Для первого опыта оставьте настройки как есть.
                <TermHint name="change"
            /></template>
            <template v-else
                >Сравним, как модель учитывает слова в двух фразах. <TermHint name="attention"
            /></template>
            Расчёт без правок отладчика. До 24 токенов на фразу. Знак ␣ означает пробел.
        </p>
        <div class="inputs">
            <label>Фраза А<textarea v-model="left" maxlength="400" /></label>
            <label v-if="mode === 'pair'"
                >Фраза Б<textarea v-model="right" maxlength="400" />
            </label>
        </div>
        <div v-if="mode === 'audit'">
            <p>
                Пустые поля — сравнить два самых вероятных продолжения. Или введите по одному
                токену, сохраняя начальный пробел, например « +».
            </p>
            <div class="row options">
                <label>Кандидат 1 <input v-model="first" type="text" placeholder="Лидер" /></label>
                <label
                    >Кандидат 2
                    <input v-model="second" type="text" placeholder="Ближайший соперник"
                /></label>
                <label
                    >Где проверять головы и нейроны
                    <select v-model="layer">
                        <option :value="0">Автовыбор</option>
                        <option v-for="i in layers" :key="i" :value="i">{{ `Слой ${i}` }}</option>
                    </select>
                </label>
            </div>
        </div>
        <div class="row">
            <button
                type="button"
                class="primary"
                :disabled="!isReady || !left.trim() || (mode === 'pair' && !right.trim())"
                @click="launch"
            >
                <span v-if="isPending">Идёт расчёт…</span>
                <span v-else>{{ mode === "pair" ? "Сравнить проходы" : "Исследовать ответ" }}</span>
            </button>
            <button type="button" @click="copy">Взять начало фразы из отладчика</button>
        </div>
    </section>
    <EffectGraph v-if="mode === 'audit' && audit" :data="audit" />
    <PairView
        v-if="mode === 'pair' && pair"
        :data="pair"
        :active="isActive"
        :ready="isReady"
        @transfer="transfer"
    />
</template>
<style scoped>
.inputs {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 22rem), 1fr));
    gap: 1rem;
}
input {
    inline-size: 11rem;
}
</style>
