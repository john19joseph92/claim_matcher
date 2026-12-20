import { ComponentFixture, TestBed } from '@angular/core/testing';
import { RepairerList } from './repairer-list';

describe('RepairerList', () => {
  let component: RepairerList;
  let fixture: ComponentFixture<RepairerList>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [RepairerList],
    }).compileComponents();

    fixture = TestBed.createComponent(RepairerList);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
