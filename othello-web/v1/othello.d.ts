export type PlayerId='random'|'early'|'persistence'|'value'|'guided'|'champion'|'graph'|'uct'|'direct0'|'consensus'|'leaf'
export interface Player {id:PlayerId; name:string; search:boolean; description:string}
export const players:readonly Player[]
export interface Position {board:string;turn:'B'|'W';ply:number}
export function initial():Position
export interface Status {legal:number[];pass:boolean;terminal:boolean;black:number;white:number}
export interface Options {player:PlayerId;seed?:number;simulations?:number;disablePersistence?:boolean;muteTerm?:number}
export interface Contribution {term:number;value:number;parent?:number}
export interface Candidate {move:number;score?:number;visits?:number;mean?:number;contributions?:Contribution[];base?:number}
export interface Inference {rounds:number[][];permanent:number[];links:{cell:number;requires:number[]}[]}
export interface Analysis {move:number|null;candidates:Candidate[];simulations:number;inference?:Inference;proposal?:number;votes?:number[];judgement?:{first:number;second:number;score:number;cut:number;base:number;contributions:Contribution[]}}
export interface Engine {
 inspect(p:Position):Status
 play(p:Position,move:number):Position
 analyze(p:Position,options:Options):Analysis
 replay(moves:number[],start?:Position):Position[]
}
export function createEngine(source?:string|URL|ArrayBuffer|WebAssembly.Module):Promise<Engine>
