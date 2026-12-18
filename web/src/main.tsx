import { createRoot } from "react-dom/client";
import { Status } from "./Status";
import { Workspace } from "./Workspace";
const statusPage = location.pathname === "/status";
if (statusPage) void import("./style.css");
else void import("./workspace.css");
createRoot(document.getElementById("root")!).render(
  statusPage ? <Status /> : <Workspace />,
);
