export interface AuthUserProfile {
  id: number;
  onboarding_done: boolean;
}

export interface AuthUser {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  created_at: string;
  profile: AuthUserProfile | null;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
}

export interface AccessTokenDto {
  access: string;
}

export interface RegistrationResponseDto {
  message: string;
}

export interface ApiErrorResponse {
  error?: {
    code?: string;
    message?: string;
    details?: unknown;
  };
  request_id?: string;
}
