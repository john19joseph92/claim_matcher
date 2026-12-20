import { Address } from './address';
import { Location } from './location';
import { Repairer } from './repairer';
import { Zone } from './zone';

export interface LocateResponse {

  address: Address;

  location: Location;

  repairers: Repairer[];

  requestId: string;

  zone: Zone;

}