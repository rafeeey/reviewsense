import { Pie, PieChart } from "recharts";
import type { Batch } from "./api";
export default function Chart({ distribution }: { distribution: Batch["summary"]["distribution"] }) {
  const segments = distribution
    .filter((item) => item.count)
    .map((item) => ({ ...item, fill: `var(--${item.label})` }));
  return (
    <PieChart width={204} height={204} accessibilityLayer={false}>
      <Pie
        data={segments}
        dataKey="count"
        nameKey="label"
        startAngle={90}
        endAngle={-270}
        innerRadius={73}
        outerRadius={97}
        stroke="var(--surface)"
        strokeWidth={3}
        isAnimationActive={false}
      />
    </PieChart>
  );
}
