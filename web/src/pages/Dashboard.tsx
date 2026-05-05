import { Activity, Bot, Phone, Webhook } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { NewCallDialog } from "@/features/calls/NewCallDialog";

const stats = [
  { label: "Jonli qo'ng'iroqlar", value: 0, icon: Activity },
  { label: "Faol agentlar", value: 1, icon: Bot },
  { label: "Bugungi qo'ng'iroqlar", value: 0, icon: Phone },
  { label: "Webhooklar", value: 0, icon: Webhook },
];

export function DashboardPage() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Dashboard</h1>
        <NewCallDialog />
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
        {stats.map((s) => (
          <Card key={s.label}>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">{s.label}</CardTitle>
              <s.icon className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{s.value}</div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Tezkor harakat</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-muted-foreground">
          Sidebar'dan kerakli bo'limni tanlang.
          <br />
          Bot agentlari, kontaktlar, kampaniyalar va jonli monitoring shu yerda.
        </CardContent>
      </Card>
    </div>
  );
}
