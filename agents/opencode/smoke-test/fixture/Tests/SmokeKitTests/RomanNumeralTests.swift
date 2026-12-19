import XCTest
@testable import SmokeKit

final class RomanNumeralTests: XCTestCase {
    func testSingleSymbols() {
        XCTAssertEqual(romanNumeral(1), "I")
        XCTAssertEqual(romanNumeral(5), "V")
        XCTAssertEqual(romanNumeral(10), "X")
        XCTAssertEqual(romanNumeral(1000), "M")
    }

    func testSubtractiveForms() {
        XCTAssertEqual(romanNumeral(4), "IV")
        XCTAssertEqual(romanNumeral(9), "IX")
        XCTAssertEqual(romanNumeral(40), "XL")
        XCTAssertEqual(romanNumeral(90), "XC")
        XCTAssertEqual(romanNumeral(400), "CD")
        XCTAssertEqual(romanNumeral(900), "CM")
    }

    func testComposite() {
        XCTAssertEqual(romanNumeral(58), "LVIII")
        XCTAssertEqual(romanNumeral(1994), "MCMXCIV")
        XCTAssertEqual(romanNumeral(2026), "MMXXVI")
        XCTAssertEqual(romanNumeral(3999), "MMMCMXCIX")
    }

    func testOutOfRange() {
        XCTAssertNil(romanNumeral(0))
        XCTAssertNil(romanNumeral(-7))
        XCTAssertNil(romanNumeral(4000))
    }
}
