import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/useAuth";
import "./DashboardPage.css";

// Shell autenticado: cabecera (usuario + logout), navegación entre secciones, y
// el <Outlet /> donde App.tsx monta la página activa (tareas, calendario...).
export function DashboardPage() {
    const { user, logout } = useAuth();

    return (
        <div className="dashboard-page">
            <header className="dashboard-header">
                <nav className="dashboard-nav">
                    <NavLink to="/" end>
                        Tareas
                    </NavLink>
                    <NavLink to="/calendar">Calendario</NavLink>
                    <NavLink to="/chat">Chat</NavLink>
                </nav>
                <div className="dashboard-user">
                    <span>Hola, {user?.email}</span>
                    <button type="button" onClick={logout}>
                        Cerrar sesión
                    </button>
                </div>
            </header>
            <main>
                <Outlet />
            </main>
        </div>
    );
}
