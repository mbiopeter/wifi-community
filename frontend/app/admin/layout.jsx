import "../../styles/admin.css";
import AdminApp from "../../components/admin/AdminApp";

export default function AdminLayout({ children }) {
  return <><AdminApp />{children}</>;
}
