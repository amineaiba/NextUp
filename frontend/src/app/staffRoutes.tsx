import type { RouteObject } from 'react-router'

/** Everything that needs to know who is logged in. */
export const staffRoutes: RouteObject[] = [
  {
    path: '/login',
    lazy: async () => ({
      Component: (await import('../features/accounts/LoginScreen')).LoginScreen,
    }),
  },
  {
    path: '/signup',
    lazy: async () => ({
      Component: (await import('../features/accounts/SignupScreen')).SignupScreen,
    }),
  },
  {
    path: '/invite',
    lazy: async () => ({
      Component: (await import('../features/accounts/InviteScreen')).InviteScreen,
    }),
  },
  {
    lazy: async () => ({ Component: (await import('./StaffShell')).StaffShell }),
    children: [
      {
        path: '/work',
        lazy: async () => ({ Component: (await import('../features/line/LineScreen')).LineScreen }),
      },
      {
        lazy: async () => ({ Component: (await import('./OwnerOnly')).OwnerOnly }),
        children: [
          {
            path: '/setup',
            lazy: async () => ({
              Component: (await import('../features/setup/SetupScreen')).SetupScreen,
            }),
          },
          {
            path: '/staff',
            lazy: async () => ({
              Component: (await import('../features/staff/StaffScreen')).StaffScreen,
            }),
          },
        ],
      },
    ],
  },
]
