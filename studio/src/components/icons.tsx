import type { SVGProps } from "react";

type IconProps = SVGProps<SVGSVGElement>;

function Icon({ children, ...props }: IconProps) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className="h-4 w-4 shrink-0"
      {...props}
    >
      {children}
    </svg>
  );
}

export function OverviewIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3.5" y="3.5" width="7" height="7" rx="2" />
      <rect x="13.5" y="3.5" width="7" height="7" rx="2" />
      <rect x="3.5" y="13.5" width="7" height="7" rx="2" />
      <rect x="13.5" y="13.5" width="7" height="7" rx="2" />
    </Icon>
  );
}

export function AgentsIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="8" r="3.2" />
      <path d="M5.5 19.2c.8-3.2 3.2-5 6.5-5s5.7 1.8 6.5 5" />
    </Icon>
  );
}

export function MissionsIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M5 5.5h9.5L19 10v8.5H5z" />
      <path d="M14.5 5.5V10H19" />
      <path d="M8 13.5h8M8 16.5h5" />
    </Icon>
  );
}

export function ApprovalsIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 3.8 19 7v5.2c0 4.1-2.8 6.9-7 8-4.2-1.1-7-3.9-7-8V7z" />
      <path d="m8.8 12.1 2.1 2.1 4.3-4.4" />
    </Icon>
  );
}

export function AuditIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M7 4.5h10v15H7z" />
      <path d="M9.5 8.5h5M9.5 12h5M9.5 15.5h3.2" />
    </Icon>
  );
}

export function TeamsIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="9" cy="8.2" r="2.6" />
      <circle cx="16.2" cy="9" r="2.1" />
      <path d="M4.6 18.6c.7-2.8 2.6-4.3 5.4-4.3s4.7 1.5 5.4 4.3" />
      <path d="M14.4 14.8c1.7.2 3 1.2 3.6 3.2" />
    </Icon>
  );
}

export function WorkflowsIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <rect x="3.6" y="4.2" width="6.2" height="5.2" rx="1.4" />
      <rect x="14.2" y="14.6" width="6.2" height="5.2" rx="1.4" />
      <path d="M9.8 6.8h3.4a2 2 0 0 1 2 2v5.8" />
    </Icon>
  );
}

export function SkillsIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 3.8 13.7 9l5.3.2-4.2 3.3 1.5 5.1L12 14.8 7.7 17.6l1.5-5.1L5 9.2 10.3 9z" />
    </Icon>
  );
}

export function KnowledgeIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M5 6.2c2.2-1.2 4.4-1.2 7 0v12.2c-2.6-1.2-4.8-1.2-7 0z" />
      <path d="M19 6.2c-2.2-1.2-4.4-1.2-7 0v12.2c2.6-1.2 4.8-1.2 7 0z" />
    </Icon>
  );
}

export function ModelsIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M12 3.8 19.2 8v8L12 20.2 4.8 16V8z" />
      <path d="M12 12 19.2 8M12 12v8.2M12 12 4.8 8" />
    </Icon>
  );
}

export function IntegrationsIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M9.2 8.2H7.4A3.4 3.4 0 0 0 7.4 15h1.8" />
      <path d="M14.8 8.2h1.8A3.4 3.4 0 0 1 16.6 15h-1.8" />
      <path d="M9.4 12h5.2" />
    </Icon>
  );
}

export function LaterIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="12" r="7.2" />
      <path d="M12 8.2v4.2l2.6 1.6" />
    </Icon>
  );
}

export function MenuIcon(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M5 7.5h14M5 12h14M5 16.5h14" />
    </Icon>
  );
}

export const NAV_ICONS = {
  "/": OverviewIcon,
  "/agents": AgentsIcon,
  "/missions": MissionsIcon,
  "/approvals": ApprovalsIcon,
  "/audit": AuditIcon,
  "/teams": TeamsIcon,
  "/workflows": WorkflowsIcon,
  "/skills": SkillsIcon,
  "/knowledge": KnowledgeIcon,
  "/models": ModelsIcon,
  "/integrations": IntegrationsIcon,
} as const;
