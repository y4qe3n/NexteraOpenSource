import { Card, CardContent, CardDescription, CardTitle } from "@/components/ui/card";

export function EmptyState({
  title,
  detail,
}: {
  title: string;
  detail: string;
}) {
  return (
    <Card>
      <CardContent className="py-10">
        <CardTitle>{title}</CardTitle>
        <CardDescription>{detail}</CardDescription>
      </CardContent>
    </Card>
  );
}
