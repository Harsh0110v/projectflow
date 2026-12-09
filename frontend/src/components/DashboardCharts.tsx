import {
    PieChart,
    Pie,
    Cell,
    BarChart,
    Bar,
    XAxis,
    YAxis,
    Tooltip,
    CartesianGrid,
    ResponsiveContainer,
    Legend,
} from "recharts";

import type {
    TaskStatusSummary,
    TaskPrioritySummary,
} from "../types/dashboard";


interface DashboardChartsProps {

    taskStatus: TaskStatusSummary[];
    taskPriorities: TaskPrioritySummary[];

}


const statusColors: Record<string, string> = {

    "To Do": "#94a3b8",
    "In Progress": "#3b82f6",
    "Review": "#eab308",
    "Done": "#16a34a",

};


const priorityColors: Record<string, string> = {

    high: "#dc2626",
    medium: "#f59e0b",
    low: "#16a34a",

};


const customColors = [
    "#8b5cf6",
    "#06b6d4",
    "#ec4899",
    "#f97316",
];


export default function DashboardCharts({

    taskStatus,
    taskPriorities,

}: DashboardChartsProps) {

    const statusData = taskStatus
        .filter((item) => item.count > 0)
        .map((item, index) => ({

            name: item.status,
            value: item.count,
            color:
                statusColors[item.status] ??
                customColors[index % customColors.length],

        }));


    const priorityData = taskPriorities.map((item) => ({

        name:
            item.priority.charAt(0).toUpperCase() +
            item.priority.slice(1),

        count: item.count,

        color: priorityColors[item.priority],

    }));


    return (

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">

            <section className="min-w-0 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">

                <h3 className="mb-4 font-semibold text-slate-800">

                    Task Status

                </h3>

                {statusData.length === 0 ? (

                    <div className="flex h-72 items-center justify-center text-sm text-slate-500">

                        No tasks available

                    </div>

                ) : (

                    <div className="h-72">

                        <ResponsiveContainer width="100%" height="100%">

                            <PieChart>

                                <Pie
                                    data={statusData}
                                    dataKey="value"
                                    nameKey="name"
                                    innerRadius={55}
                                    outerRadius={90}
                                    paddingAngle={3}
                                >

                                    {statusData.map((item) => (

                                        <Cell
                                            key={item.name}
                                            fill={item.color}
                                        />

                                    ))}

                                </Pie>

                                <Tooltip />

                                <Legend />

                            </PieChart>

                        </ResponsiveContainer>

                    </div>

                )}

            </section>


            <section className="min-w-0 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">

                <h3 className="mb-4 font-semibold text-slate-800">

                    Task Priorities

                </h3>

                <div className="h-72">

                    <ResponsiveContainer width="100%" height="100%">

                        <BarChart data={priorityData}>

                            <CartesianGrid
                                strokeDasharray="3 3"
                                vertical={false}
                            />

                            <XAxis dataKey="name" />

                            <YAxis allowDecimals={false} />

                            <Tooltip />

                            <Bar
                                dataKey="count"
                                name="Tasks"
                                radius={[6, 6, 0, 0]}
                            >

                                {priorityData.map((item) => (

                                    <Cell
                                        key={item.name}
                                        fill={item.color}
                                    />

                                ))}

                            </Bar>

                        </BarChart>

                    </ResponsiveContainer>

                </div>

            </section>

        </div>

    );

}