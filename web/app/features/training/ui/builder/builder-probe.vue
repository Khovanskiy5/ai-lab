<script setup lang="ts">
import { computed, ref } from "vue";

import type { Result } from "../../model/builder";
import { fmt, signed } from "../../model/numbers";

const { result } = defineProps<{
    /** Текущий снимок модели. */
    result: Result;
}>();
const coordinate = ref(0);
const probe = computed(() => {
    const row = result.probe;
    const index = coordinate.value;
    const before = row.before[index];
    const after = row.after[index];
    const change = before !== undefined && after !== undefined ? signed(after - before) : "—";
    return { before, after, gradient: row.gradient?.[index], change };
});
</script>

<template>
    <section>
        <div class="row between">
            <h3>Один вес для слова «{{ result.predictions[0]?.target }}»</h3>
            <label
                >Координата
                <select v-model="coordinate">
                    <option v-for="i in result.config.width" :key="i" :value="i - 1">
                        {{ i - 1 }}
                    </option>
                </select>
            </label>
        </div>
        <dl class="probe">
            <div>
                <dt>До</dt>
                <dd>{{ fmt(probe.before) }}</dd>
            </div>
            <div>
                <dt>Градиент</dt>
                <dd>{{ fmt(probe.gradient) }}</dd>
            </div>
            <div>
                <dt>Изменение</dt>
                <dd>{{ result.phase === "updated" ? probe.change : "—" }}</dd>
            </div>
            <div>
                <dt>После</dt>
                <dd>{{ result.phase === "updated" ? fmt(probe.after) : "—" }}</dd>
            </div>
        </dl>
        <small>
            Этот вес умножается на координату {{ coordinate }} после нормализации. Градиент
            показывает, как меняется ошибка при малом увеличении веса.
            <template v-if="result.config.optimizer === 'SGD'"
                >SGD: изменение = −{{ fmt(result.config.rate) }} × (градиент + 0,01 ×
                вес).</template
            >
            <template v-else-if="result.config.optimizer === 'Adam'"
                >Adam учитывает историю градиентов, добавляя 0,01 × вес к градиенту.</template
            >
            <template v-else
                >AdamW учитывает историю градиентов и отдельно уменьшает вес на скорость × 0,01 ×
                вес.</template
            >
        </small>
    </section>
</template>

<style scoped>
.probe {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    padding: 12px;
    border-radius: 8px;
    background: var(--color-wash);
}
dt {
    font-size: 13px;
    color: var(--color-muted);
}
dd {
    margin: 0;
    font-weight: 600;
}
@media (max-width: 600px) {
    .probe {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}
</style>
