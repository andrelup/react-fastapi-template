import { Link } from 'react-router-dom';
import { useAuth } from '@/features/auth';
import type { UserRole } from '@/features/auth';
import { Avatar } from '@/components/ui/Avatar';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent } from '@/components/ui/Card';

const ROLE_LABELS: Record<UserRole, string> = {
  admin: 'Administrador',
  editor: 'Editor',
  viewer: 'Lector',
};

/**
 * Home page, shown right after login: who the session belongs to (name, email
 * and role) and where to go next. Everything on it is template code except
 * the catalogue link, which belongs to the example domain and goes with it.
 */
const HomePage = () => {
  const { user } = useAuth();

  return (
    <>
      <h1 className="font-serif text-3xl font-bold tracking-[-0.015em] text-ink md:text-[34px]">
        Hola{user?.name ? `, ${user.name}` : ''}
      </h1>
      <p className="mt-2 max-w-[460px] text-[15px] text-body md:text-base">
        Este es el punto de partida de tu cuenta.
      </p>

      {user && (
        <Card className="mt-6 max-w-[460px]">
          <CardContent className="flex items-center gap-3 pt-5">
            <Avatar name={user.name} size="md" />
            <div className="min-w-0 flex-1">
              <p className="truncate font-semibold text-ink">{user.name}</p>
              <p className="truncate text-[13px] text-muted">{user.email}</p>
            </div>
            <Badge aria-label={`Rol: ${ROLE_LABELS[user.role]}`}>{ROLE_LABELS[user.role]}</Badge>
          </CardContent>
        </Card>
      )}

      <div className="mt-6 flex flex-wrap gap-3">
        <Button asChild>
          <Link to="/items">Explorar catálogo</Link>
        </Button>
        <Button asChild variant="outline">
          <Link to="/components-ui">Ver componentes UI</Link>
        </Button>
      </div>
    </>
  );
};

// Default export required for React.lazy().
export default HomePage;
