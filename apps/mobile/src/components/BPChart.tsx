import { View, Text, StyleSheet, Dimensions } from "react-native";
import { Line, Polyline, Svg, Text as SvgText } from "react-native-svg";

interface BPDataPoint {
  date: string;
  systolic: number;
  diastolic: number;
}

interface BPChartProps {
  data: BPDataPoint[];
}

const { width } = Dimensions.get("window");
const CHART_WIDTH = Math.max(width - 32, 240);
const CHART_HEIGHT = 200;
const PADDING = { left: 38, right: 12, top: 12, bottom: 34 };
const PLOT_WIDTH = CHART_WIDTH - PADDING.left - PADDING.right;
const PLOT_HEIGHT = CHART_HEIGHT - PADDING.top - PADDING.bottom;

export const BPChart = ({ data }: BPChartProps) => {
  if (!data || data.length === 0) return null;

  const sortedData = [...data].sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime());

  const maxSystolic = Math.max(...sortedData.map((d) => d.systolic));
  const minDiastolic = Math.min(...sortedData.map((d) => d.diastolic));
  const maxY = Math.max(maxSystolic + 20, 180);
  const minY = Math.min(minDiastolic - 10, 40);
  const range = Math.max(maxY - minY, 1);

  const xFor = (index: number) =>
    sortedData.length === 1
      ? PADDING.left + PLOT_WIDTH / 2
      : PADDING.left + (index / (sortedData.length - 1)) * PLOT_WIDTH;
  const yFor = (value: number) => PADDING.top + ((maxY - value) / range) * PLOT_HEIGHT;

  const systolicPoints = sortedData
    .map((d, i) => `${xFor(i)},${yFor(d.systolic)}`)
    .join(" ");
  const diastolicPoints = sortedData
    .map((d, i) => `${xFor(i)},${yFor(d.diastolic)}`)
    .join(" ");

  const yTicks = [90, 120, 140, 160, 180].filter((tick) => tick >= minY && tick <= maxY);
  const labelStep = Math.max(1, Math.ceil(sortedData.length / 4));

  return (
    <View style={styles.container}>
      <View style={styles.legend}>
        <View style={styles.legendItem}>
          <View style={[styles.legendColor, { backgroundColor: "#C62828" }]} />
          <Text style={styles.legendText}>Systolic</Text>
        </View>
        <View style={styles.legendItem}>
          <View style={[styles.legendColor, { backgroundColor: "#1976D2" }]} />
          <Text style={styles.legendText}>Diastolic</Text>
        </View>
      </View>
      <Svg width={CHART_WIDTH} height={CHART_HEIGHT}>
        {yTicks.map((tick) => (
          <Line
            key={`grid-${tick}`}
            x1={PADDING.left}
            x2={CHART_WIDTH - PADDING.right}
            y1={yFor(tick)}
            y2={yFor(tick)}
            stroke="#f0f0f0"
            strokeDasharray="4 2"
          />
        ))}
        {yTicks.map((tick) => (
          <SvgText
            key={`label-${tick}`}
            x={PADDING.left - 6}
            y={yFor(tick) + 3}
            fill="#666"
            fontSize={10}
            textAnchor="end"
          >
            {tick}
          </SvgText>
        ))}
        {sortedData.map((d, i) =>
          i % labelStep === 0 || i === sortedData.length - 1 ? (
            <SvgText
              key={`x-${i}`}
              x={xFor(i)}
              y={CHART_HEIGHT - 10}
              fill="#666"
              fontSize={10}
              textAnchor="middle"
            >
              {new Date(d.date).toLocaleDateString("en-US", { month: "short", day: "numeric" })}
            </SvgText>
          ) : null
        )}
        <Polyline points={systolicPoints} fill="none" stroke="#C62828" strokeWidth={2} />
        <Polyline points={diastolicPoints} fill="none" stroke="#1976D2" strokeWidth={2} />
      </Svg>
    </View>
  );
};

const styles = StyleSheet.create({
  container: { marginHorizontal: 16, marginBottom: 16 },
  legend: { flexDirection: "row", justifyContent: "center", gap: 16, marginBottom: 8 },
  legendItem: { flexDirection: "row", alignItems: "center", gap: 4 },
  legendColor: { width: 12, height: 3, borderRadius: 2 },
  legendText: { fontSize: 12, color: "#666" },
});
