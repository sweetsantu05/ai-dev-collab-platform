export interface OnboardingState {
  dismissed: boolean;
  invitationSent: boolean;
  exploredAi: boolean;
}

const empty: OnboardingState = {
  dismissed: false,
  invitationSent: false,
  exploredAi: false,
};

export function onboardingKey(workspaceId: string, userId: string) {
  return `devcollab-onboarding:${userId}:${workspaceId}`;
}

export function readOnboardingState(key: string): OnboardingState {
  try {
    const stored = localStorage.getItem(key);
    return stored ? { ...empty, ...JSON.parse(stored) } : { ...empty };
  } catch {
    return { ...empty };
  }
}

export function writeOnboardingState(key: string, state: OnboardingState) {
  try {
    localStorage.setItem(key, JSON.stringify(state));
  } catch {
    // Setup can continue if browser storage is disabled or full.
  }
}
