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
