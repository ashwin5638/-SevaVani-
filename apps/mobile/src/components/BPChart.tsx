import { View, Text, StyleSheet, Dimensions } from "react-native";
import {
  VictoryChart,
  VictoryLine,
  VictoryAxis,
  VictoryTheme,
  VictoryTooltip,
} from "victory-native";

interface BPDataPoint {
  date: string;
  systolic: number;
  diastolic: number;
}

interface BPChartProps {
  data: BPDataPoint[];
}

const { width } = Dimensions.get("window");
const CHART_WIDTH = width - 32;
const CHART_HEIGHT = 200;

export const BPChart = ({ data }: BPChartProps) => {
  if (!data || data.length === 0) return null;

  const sortedData = [...data].sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime());

  const systolicData = sortedData.map((d, i) => ({
    x: i,
    y: d.systolic,
    date: d.date,
  }));

  const diastolicData = sortedData.map((d, i) => ({
    x: i,
    y: d.diastolic,
    date: d.date,
  }));

  const maxSystolic = Math.max(...systolicData.map(d => d.y));
  const minDiastolic = Math.min(...diastolicData.map(d => d.y));
  const maxY = Math.max(maxSystolic + 20, 180);
  const minY = Math.min(minDiastolic - 10, 40);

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
      <VictoryChart
        width={CHART_WIDTH}
        height={CHART_HEIGHT}
        domainPadding={{ x: 20, y: 10 }}
        theme={VictoryTheme.material}
      >
        <VictoryAxis
          tickValues={sortedData.map((_, i) => i)}
          tickFormat={(value) => {
            const d = sortedData[value];
            return d ? new Date(d.date).toLocaleDateString("en-US", { month: "short", day: "numeric" }) : "";
          }}
          style={{
            axis: { stroke: "#ddd" },
            tickLabels: { fontSize: 10, fill: "#666", angle: -45 },
            ticks: { stroke: "#ddd" },
          }}
        />
        <VictoryAxis
          dependentAxis
          domain={[minY, maxY]}
          tickValues={[90, 120, 140, 160, 180]}
          style={{
            axis: { stroke: "#ddd" },
            tickLabels: { fontSize: 10, fill: "#666" },
            ticks: { stroke: "#ddd" },
            grid: { stroke: "#f0f0f0", strokeDasharray: "4,2" },
          }}
        />
        <VictoryLine
          data={systolicData}
          x="x"
          y="y"
          interpolation="natural"
          style={{
            data: { stroke: "#C62828", strokeWidth: 2 },
            labels: { fontSize: 10, fill: "#C62828" },
          }}
          labels={(d) => `${d.y}`}
          labelComponent={<VictoryTooltip />}
        />
        <VictoryLine
          data={diastolicData}
          x="x"
          y="y"
          interpolation="natural"
          style={{
            data: { stroke: "#1976D2", strokeWidth: 2 },
            labels: { fontSize: 10, fill: "#1976D2" },
          }}
          labels={(d) => `${d.y}`}
          labelComponent={<VictoryTooltip />}
        />
      </VictoryChart>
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