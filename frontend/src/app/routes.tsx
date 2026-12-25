import { createBrowserRouter } from 'react-router'
import { LoadingPage } from '../ui/MessagePage'
import { AppError } from './AppError'
import { NotFound } from './NotFound'
import { Shell } from './Shell'
import { staffRoutes } from './staffRoutes'

// Every feature is lazy: a client's phone never downloads the staff screens.
export const router = createBrowserRouter([
  {
    Component: Shell,
    ErrorBoundary: AppError,
    HydrateFallback: LoadingPage,
    children: [
      {
        path: '/b/:businessId',
        lazy: async () => ({ Component: (await import('../features/join/JoinScreen')).JoinScreen }),
      },
      {
        path: '/t/:entryId',
        lazy: async () => ({
          Component: (await import('../features/ticket/TicketScreen')).TicketScreen,
        }),
      },
      {
        path: '/tv/:businessId',
        lazy: async () => ({
          Component: (await import('../features/display/DisplayScreen')).DisplayScreen,
        }),
      },
      {
        lazy: async () => ({ Component: (await import('./SessionRoot')).SessionRoot }),
        children: staffRoutes,
      },
      { path: '*', Component: NotFound },
    ],
  },
])
