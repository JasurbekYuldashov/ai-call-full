import { useQuery } from "@tanstack/react-query";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import api from "@/lib/api";

type Stats = {
  organizations_total: number;
  organizations_active: number;
  users_total: number;
  calls_total: number;
  errors_24h: number;
};

export function AdminStatsPage() {
  const { data } = useQuery<Stats>({
    queryKey: ["admin-stats"],
    queryFn: async () => (await api.get<Stats>("/admin/stats")).data,
  });

  const tile = (label: string, value: number | undefined) => (
    <Card>
      <CardHeader><CardTitle className="text-sm text-muted-foreground">{label}</CardTitle></CardHeader>
      <CardContent><div className="text-3xl font-bold">{value ?? "—"}</div></CardContent>
    </Card>
  );

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Statistics</h1>
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        {tile("Organizations", data?.organizations_total)}
        {tile("Active orgs", data?.organizations_active)}
        {tile("Users", data?.users_total)}
        {tile("Total calls", data?.calls_total)}
        {tile("Errors 24h", data?.errors_24h)}
      </div>
    </div>
  );
}
