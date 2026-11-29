import {
  Activity,
  CheckCircle2,
  Fingerprint,
  LockKeyhole,
  ShieldCheck,
  Users,
} from "lucide-react";
import { PageHeading } from "@/components/page-heading";
import { StatusBadge } from "@/components/status-badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { auditEvents, securityRoles } from "@/lib/demo-data";

const controls = [
  {
    title: "Tenant boundary",
    detail: "API requests are scoped to an authorized tenant context.",
    status: "Implemented in API",
    icon: LockKeyhole,
  },
  {
    title: "Reviewer separation",
    detail: "Source author, rights reviewer and clinical approver must be distinct actors.",
    status: "Implemented in API",
    icon: Users,
  },
  {
    title: "Audit integrity",
    detail: "Hash-linked event history with immutable event records.",
    status: "Implemented in API",
    icon: Fingerprint,
  },
  {
    title: "Production identity",
    detail: "Workstation sign-in and external identity-provider integration are not connected to this frontend preview.",
    status: "Not connected",
    icon: ShieldCheck,
  },
];

export function AdminSecurity() {
  return (
    <>
      <PageHeading
        eyebrow="Governance · access and audit"
        title="Admin & security"
        description="A read-only view of the API's access boundaries and synthetic audit events. No membership or security setting can be changed from this preview."
      />

      <div className="mb-5 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        {controls.map((control) => {
          const Icon = control.icon;
          return (
            <Card key={control.title}>
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <span className="flex size-9 items-center justify-center rounded-xl bg-slate-100 text-slate-600">
                    <Icon size={17} aria-hidden="true" />
                  </span>
                  {control.status === "Implemented in API" ? (
                    <CheckCircle2 size={15} className="text-emerald-600" aria-label="Implemented" />
                  ) : (
                    <Activity size={15} className="text-amber-600" aria-label="Not connected" />
                  )}
                </div>
                <h2 className="mt-4 text-xs font-bold text-slate-800">{control.title}</h2>
                <p className="mt-1 min-h-10 text-[11px] leading-4 text-slate-500">{control.detail}</p>
                <div className="mt-3"><StatusBadge status={control.status} /></div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)]">
        <Card>
          <CardHeader>
            <CardTitle>Role model</CardTitle>
            <CardDescription>Role descriptions from the API; no real users are listed.</CardDescription>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Role</TableHead>
                  <TableHead>Scope</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {securityRoles.map((role) => (
                  <TableRow key={role.role}>
                    <TableCell>
                      <p className="text-xs font-semibold text-slate-800">{role.role}</p>
                      <p className="mt-1 max-w-[240px] text-[10px] leading-4 text-slate-400">{role.access}</p>
                    </TableCell>
                    <TableCell className="text-xs">{role.scope}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Audit activity</CardTitle>
              <StatusBadge status="Synthetic events" />
            </div>
            <CardDescription>Static illustration. Live audit data is not connected in M9 preview.</CardDescription>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Time</TableHead>
                  <TableHead>Action</TableHead>
                  <TableHead>Outcome</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {auditEvents.map((event) => (
                  <TableRow key={event.time + event.action}>
                    <TableCell className="whitespace-nowrap font-mono text-[10px] text-slate-500">{event.time}</TableCell>
                    <TableCell>
                      <p className="font-mono text-[10px] text-slate-700">{event.action}</p>
                      <p className="mt-1 text-[10px] text-slate-400">{event.actor}</p>
                    </TableCell>
                    <TableCell><StatusBadge status={event.outcome} /></TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
