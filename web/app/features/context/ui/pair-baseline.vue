<script setup lang="ts">
import { percent } from "../../../contracts/trace";
import type { Comparison } from "../model/context";

defineProps<{
    /** Исходные прогнозы обоих контекстов. */ comparison: Comparison;
}>();
const sides = ["a", "b"] as const;
</script>

<template>
    <section>
        <h3>Прогноз без вмешательства</h3>
        <div class="columns baseline">
            <div v-for="side in sides" :key="side">
                <b>{{ side.toUpperCase() }} · {{ comparison[side] }}</b>
                <div class="row tokens">
                    <code
                        v-for="(token, i) in side === 'a'
                            ? comparison.tokens_a
                            : comparison.tokens_b"
                        :key="i"
                        >{{ token }}</code
                    >
                </div>
                Лидер:
                <strong>{{ (side === "a" ? comparison.source : comparison.base).leader }}</strong>
                · {{ percent((side === "a" ? comparison.source : comparison.base).confidence) }}
            </div>
        </div>
        <p>
            Отслеживаем лидера A <code>{{ comparison.source.leader }}</code> (ID
            {{ comparison.source.leader_id }}). В B его вероятность
            {{ percent(comparison.base.probability) }}, место {{ comparison.base.rank }}.
        </p>
    </section>
</template>

<style scoped src="../styles/columns.css"></style>

<style scoped>
.baseline {
    margin-top: 14px;
}
.tokens {
    gap: 4px;
    margin: 8px 0;
}
</style>
