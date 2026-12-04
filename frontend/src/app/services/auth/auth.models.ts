import { Profile } from '../profile/profile.models';

export interface AuthUser {
  id: number;
  email: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: AuthUser;
  profile: Profile;
}

export interface SessionResponse {
  user: AuthUser;
  profile: Profile;
}

export interface AccountUpdate {
  display_name?: string;
  email?: string;
  current_password?: string;
  new_password?: string;
}
