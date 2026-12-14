<script setup lang="ts">
import { computed, ref, watch } from "vue";

import { n } from "../../model/equation-core";
import { explain, sandbox, type Selection } from "../../model/equations";

const { selection, coord, actual } = defineProps<{
    /** Источник, операция и вмешательства в этом кадре. */
    selection: Selection;
    /** Индекс в показанном векторе. */
    coord: number;
    /** Значение из снимка, а не из формулы. */
    actual: number;
}>();
const term = ref(0);
const draft = ref("");
const check = computed(() => explain({ ...selection, coord }, selection.stage, actual, term.value));
const trial = computed(() => check.value && sandbox(check.value, draft.value));
const notice = computed(() => {
    const { frame, stage, isMasked } = selection;
    if (stage === "end" && frame.patched === true) {
        return "В снимке — перенесённый выход, в формуле — сумма до переноса.";
    }
    if (stage === "mixed" && isMasked) {
        return "В снимке голова обнулена. Формула показывает смесь до отключения.";
    }
    if (stage === "neurons" && frame.edit?.neuron === coord) {
        return "В снимке — изменённая активация, в формуле — результат до правки.";
    }
    return "";
});
function reset(): void {
    draft.value = check.value ? String(check.value.input) : "";
}
watch(check, reset, { immediate: true });
</script>
<template>
    <section class="equation">
        <b>Разбор координаты [{{ coord }}]</b>
        <p v-if="selection.stage === 'before'">
            Это вход слоя, а не результат операции внутри него.
        </p>
        <p v-else-if="selection.frame.bypass">Слой пропущен. Выход взят со входа без вычислений.</p>
        <template v-else-if="check">
            <label v-if="selection.stage === 'logits'">
                Слагаемое Q × K
                <select v-model="term">
                    <option v-for="i in selection.snapshot.q?.length" :key="i" :value="i - 1">
                        {{ i - 1 }}
                    </option>
                </select>
            </label>
            <p>{{ check.formula }}</p>
            <code>{{ check.substitution }} ≈ {{ n(check.result) }}</code>
            <p>
                В снимке: {{ n(actual) }} · <b>|Δ| = {{ n(check.error) }}</b>
            </p>
            <p v-if="notice">{{ notice }}</p>
            <p v-else>Последние цифры могут отличаться из-за округления и порядка сложения.</p>
            <b>Песочница</b>
            <p>Меняется только эта формула в копии. Модель и снимок остаются прежними.</p>
            <div class="row">
                <label>
                    {{ check.operand }}
                    <input v-model="draft" type="text" inputmode="decimal" />
                </label>
                <button type="button" @click="reset">Сбросить</button>
            </div>
            <p role="status">
                <template v-if="trial === undefined"
                    >Проверьте число: ввод и результат должны быть конечными.</template
                >
                <template v-else>
                    В копии: {{ n(trial) }} · изменение от расчёта: {{ n(trial - check.result) }}
                </template>
            </p>
        </template>
        <p v-else>В этом снимке недостаточно операндов для проверки.</p>
    </section>
</template>
<style scoped>
.equation {
    margin-block-start: 1rem;
    border-block-start: 1px solid var(--color-edge);
    padding-block-start: 1rem;
    overflow-wrap: anywhere;
}
label {
    display: block;
    max-inline-size: 100%;
}
input {
    inline-size: min(100%, 22ch);
}
</style>
